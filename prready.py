"""Refuse a pull request built on a stale kit or a stale decomp.

    python prready.py kit       last step before a pull request on ZevyaDev/dqix-decomp-kit
    python prready.py decomp    last step before a pull request on ZevyaDev/dqix-decomp
    python prready.py --hook    Claude Code PreToolUse hook: blocks `gh pr create` until READY, and
                                `gh pr merge` on the decomp, which lands through landpr.sh

Fetches the published kit and decomp-matching and compares your commits with them. Exit 0: READY.
1: NOT READY, one line per problem saying what to do. 2: a fetch failed, or the hook blocked.
Both refuse added comments and docstrings. decomp, once nothing else is wrong, ports the usa wiring to
eur and jpn (regionsync.py) and builds all three regions: `ninja check`, and `ninja sha1` with
arm7_bios.bin. PRREADY_SKIP_BUILD=1 skips that for a caller that builds every region itself.
"""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ["DQIX_NO_FRESHNESS"] = "1"
import delinked
import gitread
import kitpaths
import namerules
from namerules import MANGLED_FREE, own_ident
import plausible
from pragmas import codegen_pragmas

sys.path.insert(0, os.path.join(kitpaths.KIT, "pad"))
import decomment

KIT, REPO = kitpaths.KIT, kitpaths.REPO
REGIONS = ("usa", "jpn", "eur")
PLAY_FACTS = re.compile(r"^naming/play/[^/]+\.json$")
RATE = re.compile(r"(?i)\b(?:(?:one|once|1)\s+(?:per|a|every|each)|every|each)\s+(?:v?frame|line|tick|vblank)\b")
CONDITION = re.compile(r"(?i)\b(?:while|when|until|unless|only|if|after|before|during|once\s+\w+\s+is)\b")
MATCH_PATHS = ("src/", "include/", "config/")
SOURCE = (".c", ".cpp", ".s")
ADDR = re.compile(r"\b(02[0-9a-fA-F]{6})\b")
FUNCTION = re.compile(r"\bkind:function\S*\s+addr:0x([0-9a-fA-F]+)")
SYMBOLS = re.compile(r"^config/([^/]+)/(.+/symbols\.txt)$")
MARKER = re.compile(r"(?m)^(<{7}|>{7})( |\r?$)")
USA_TAG = re.compile(r"(?m)^// USA: \S+")
REGION_ONLY = re.compile(r"(?m)^#if defined\((jpn|eur)\)\s*$")


DEFAULT_NAME = re.compile(r"^(func|data)_(ov\d{3}_)?(jpn_|eur_)?[0-9a-f]{8}(_\w+)?$")
SYMBOL_ADDR = re.compile(r"\baddr:0x([0-9a-fA-F]+)")
OVERLAY_PATH = re.compile(r"/overlays/(ov\d{3})/")


def renames_from(path):
    if not path:
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def with_renames(text, renames):
    if not renames:
        return text
    return re.sub(r"\b[A-Za-z_]\w*\b(?!\.(?:cpp|c|hpp|h|inc|s)\b)", lambda m: renames.get(m.group(0), m.group(0)), text)


def keeps_address(line, path, usa_tails):
    parts = line.split()
    tail = namerules.address_of(own_ident(parts[0]) or "") if parts else None
    if not tail:
        return False
    m = re.fullmatch(r"(?:(ov\d{3})_)?(?:(jpn|eur)_)?([0-9a-f]{8})", tail)
    if not m.group(2):
        return tail in usa_tails
    addr = SYMBOL_ADDR.search(line)
    overlay = OVERLAY_PATH.search("/" + path)
    return bool(addr) and int(m.group(3), 16) == int(addr.group(1), 16) and f"config/{m.group(2)}/" in path \
        and m.group(1) == (overlay.group(1) if overlay else None)


def usa_tails(tip):
    paths = [p for p in files(REPO, tip, "config/usa") if p.endswith("symbols.txt")]
    texts = gitread.blobs(REPO, [f"{tip}:{p}" for p in paths]).values()
    return {namerules.address_of(own_ident(n) or "") for t in texts for n in names(t)} - {None}


def toolchain_name(name):
    return name.startswith(("@", ".", "__sinit", "_ZZ", "_ZT", "_ZGV")) or "$" in name


def upstream_names(tip, repo=None):
    paths = [p for p in files(repo or REPO, tip, "config") if p.endswith("symbols.txt")]
    texts = gitread.blobs(repo or REPO, [f"{tip}:{p}" for p in paths]).values()
    full = set().union(*(names(t) for t in texts))
    idents = {own_ident(n) for n in full} | {c for n in full for c in re.findall(r"\d+([A-Za-z_]\w*)", n)}
    return full, idents


def not_upstream(name, full, idents):
    if DEFAULT_NAME.match(name) or toolchain_name(name) or name in full:
        return False
    ident = own_ident(name)
    return not ident or not (DEFAULT_NAME.match(ident) or ident in idents)


def signature_only(old, new):
    a, b = MANGLED_FREE.match(old), MANGLED_FREE.match(new or "")
    if not a or not b or a.group(1) != b.group(1):
        return False
    n = int(a.group(1))
    return old[a.end():a.end() + n] == new[b.end():b.end() + n] and old != new


def region_tagged(text):
    if USA_TAG.search(text):
        return True
    m = REGION_ONLY.search(text)
    return bool(m) and bool(re.search(r"(?m)^// %s: \S+" % m.group(1).upper(), text))


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def published(repo, url, branch):
    if git(repo, "fetch", "-q", url, branch).returncode != 0:
        print(f"FETCH FAILED {url} {branch} in {repo}", file=sys.stderr)
        sys.exit(2)
    return git(repo, "rev-parse", "FETCH_HEAD").stdout.strip()


def behind(repo, tip):
    return int(git(repo, "rev-list", "--count", f"HEAD..{tip}").stdout.strip() or 0)


def gained(pair):
    return plausible.gained(*pair)


def plausible_gained(pairs):
    if len(pairs) < 200:
        return [gained(p) for p in pairs]
    with ProcessPoolExecutor(kitpaths.workers()) as pool:
        return list(pool.map(gained, pairs, chunksize=32))


class Tree:
    def __init__(self, repo):
        self.repo, self.cache = repo, {}

    def prefetch(self, rev, paths):
        specs = [f"{rev}:{p}" for p in paths if f"{rev}:{p}" not in self.cache]
        self.cache.update(gitread.blobs(self.repo, specs))

    def show(self, rev, path):
        self.prefetch(rev, [path])
        return self.cache.get(f"{rev}:{path}", "")


def files(repo, rev, root):
    return git(repo, "ls-tree", "-r", "--name-only", rev, root).stdout.split()


def delinks(tree, rev, root):
    names = [n for n in files(tree.repo, rev, root) if n.endswith("delinks.txt")]
    tree.prefetch(rev, names)
    return [tree.show(rev, n) for n in names]


def landed_functions(repo, rev, root):
    tree, found = Tree(repo), set()
    names = [n for n in files(repo, rev, root) if n.endswith("delinks.txt")]
    tree.prefetch(rev, names + [n[:-len("delinks.txt")] + "symbols.txt" for n in names])
    for n in names:
        texts = [tree.show(rev, n)]
        funcs = FUNCTION.findall(tree.show(rev, n[:-len("delinks.txt")] + "symbols.txt"))
        found |= {int(a, 16) for a in funcs if delinked.covers(int(a, 16), texts)}
    return found


def diff_lines(repo, tip, path, sign):
    return gitread.diff_lines(repo, [f"{tip}...HEAD"], [path]).get(path, ([], []))[sign == "-"]


def names(text):
    return {l.split()[0] for l in text.splitlines() if l.strip()}


def addrs(text):
    return {l.split()[0]: a.group(1).lower() for l in text.splitlines()
            if l.strip() and (a := re.search(r"\baddr:(0x[0-9a-fA-F]+)", l))}


def staleness():
    problems = []
    kit_tip = published(KIT, kitpaths.KIT_URL, kitpaths.KIT_BRANCH)
    n = behind(KIT, kit_tip)
    if n:
        problems.append(f"KIT BEHIND by {n} commit(s): run python kit_update.py, re-run selfcheck.py and "
                        "regress.py, re-gate what you changed")
    decomp_tip = published(REPO, kitpaths.DECOMP_URL, kitpaths.DECOMP_BRANCH)
    n = behind(REPO, decomp_tip)
    if n:
        problems.append(f"DECOMP BEHIND by {n} commit(s): in {REPO} run git pull --rebase "
                        f"{kitpaths.DECOMP_URL} {kitpaths.DECOMP_BRANCH}, then python tools/configure.py usa "
                        "&& ninja check")
    return problems, kit_tip, decomp_tip


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def unconditioned_rates(old, new):
    try:
        before = set(strings(json.loads(old))) if old.strip() else set()
        after = list(strings(json.loads(new)))
    except ValueError:
        return []
    out = []
    for text in after:
        if text in before:
            continue
        for m in RATE.finditer(text):
            start = max(text.rfind(c, 0, m.start()) for c in "(;,:") + 1
            ends = [i for i in (text.find(c, m.end()) for c in ");,") if i >= 0] + [len(text)]
            if not CONDITION.search(text[start:min(ends)]):
                out.append(text[start:min(ends)].strip())
    return out


def added_comments(repo, base, paths, renames=None):
    shown = gitread.blobs(repo, [f"{rev}:{p}" for p in paths for rev in (base, "HEAD")])
    return {p: found for p in paths
            if (found := decomment.added(with_renames(shown.get(f"{base}:{p}", ""), renames), shown.get(f"HEAD:{p}", ""), p))}


def kit(kit_tip, decomp_tip):
    problems = []
    base = git(KIT, "merge-base", kit_tip, "HEAD").stdout.strip() or kit_tip
    changed = git(KIT, "diff", "--name-only", "--diff-filter=AMR", f"{base}..HEAD").stdout.split()
    for path, found in added_comments(KIT, base, [p for p in changed if p.endswith(decomment.CODE)]).items():
        problems.append(f"COMMENT {path}: adds {len(found)} comment(s) or docstring(s), first {found[0][:80]!r}; "
                        "a name, a smaller function or the usage text says it")
    facts = [p for p in changed if PLAY_FACTS.match(p)]
    shown = gitread.blobs(KIT, [f"{rev}:{p}" for p in facts for rev in (base, "HEAD")])
    for path in facts:
        for clause in unconditioned_rates(shown.get(f"{base}:{path}", ""), shown.get(f"HEAD:{path}", "")):
            problems.append(f"UNCONDITIONED RATE {path}: {clause[:100]!r}; a fact states when it holds "
                            "(while, until, only when), from a run that shows both sides")
    if git(KIT, "diff", "--name-only", f"{kit_tip}...HEAD", "--", "worker_src/deadends.md").stdout.strip():
        problems.append("NO DEAD ENDS: the kit takes no worker_src/deadends.md change; record the miss in $SP "
                        "(blocker.py, the handoff) and open the pull request from a branch without it")
    landed = landed_functions(REPO, decomp_tip, "config/usa/arm9")
    cited = dict.fromkeys(a.lower() for l in diff_lines(KIT, kit_tip, "worker_src/core.md", "+") for a in ADDR.findall(l))
    for addr in cited:
        if int(addr, 16) not in landed:
            problems.append(f"UNPROVEN CITATION {addr} in core.md: not matched on {kitpaths.DECOMP_BRANCH}; "
                            "land the match first or cite a landed address")
    return problems


def decomp(decomp_tip):
    problems = []
    changed = git(REPO, "diff", "--name-only", f"{decomp_tip}...HEAD").stdout.split()
    lines = gitread.diff_lines(REPO, [f"{decomp_tip}...HEAD"], ["src", "include", "config"])
    plus = lambda path: lines.get(path, ([], []))[0]
    minus = lambda path: lines.get(path, ([], []))[1]
    regions = [p.rstrip("/").split("/")[-1] for p in git(REPO, "ls-tree", "-d", "--name-only", "HEAD", "config/").stdout.split()]
    tree = Tree(REPO)
    symbols = [m for m in map(SYMBOLS.match, changed) if m]
    tree.prefetch("HEAD", [p for p in changed if p.startswith(MATCH_PATHS)]
                  + [f"config/{r}/{m.group(2)}" for m in symbols for r in regions])
    tree.prefetch(decomp_tip, [p for p in changed if p.startswith(("src/", "config/usa/"))])
    show = lambda repo, rev, path: tree.show(rev, path)
    reviewed = set(filter(None, os.environ.get("PRREADY_REVIEWED", "").split(os.pathsep)))
    for path in changed:
        if not path.startswith(MATCH_PATHS):
            if path not in reviewed:
                problems.append(f"OUTSIDE A MATCH {path}: differs from {kitpaths.DECOMP_BRANCH}; restore it with "
                                f"git checkout {decomp_tip[:10]} -- {path}, or send it as its own pull request")
        elif MARKER.search(show(REPO, "HEAD", path)):
            problems.append(f"CONFLICT MARKERS in {path}")
    wired = "\n".join(delinks(tree, "HEAD", "config"))
    added = git(REPO, "diff", "--name-only", "--diff-filter=A", f"{decomp_tip}...HEAD", "--", "src").stdout.split()
    for path in added:
        if path.endswith(SOURCE) and f"{path}:" not in wired:
            problems.append(f"DEAD FILE {path}: no delinks.txt entry names it; delete it")
        elif path.endswith((".c", ".cpp")) and not region_tagged(show(REPO, "HEAD", path)):
            problems.append(f"NO USA TAG {path}: put `// USA: <USA symbol>` on the line above the definition")
    sources = [p for p in changed if p.startswith("src/") and p.endswith((".c", ".cpp"))]
    renames = renames_from(os.environ.get("PRREADY_RENAMES"))
    pairs = [(with_renames(show(REPO, decomp_tip, p), renames), show(REPO, "HEAD", p)) for p in sources]
    for path, new in zip(sources, plausible_gained(pairs)):
        if new:
            problems.append(f"IMPLAUSIBLE {path}: adds {', '.join(new)}; write what a developer wrote "
                            f"(worker_src/core.md, NATURAL FORMS THAT MATCH WHERE A TRICK DID)")
    named = [p for p in changed if p.startswith(("src/", "include/")) and p.endswith((".c", ".cpp", ".h"))
             and os.path.isfile(f"{REPO}/{p}")]
    if named:
        import plainnames
        for line in plainnames.check(REPO, named, decomp_tip):
            problems.append(f"{line} (python plainnames.py fix {line.split()[4].rsplit(':', 1)[0]})")
    code = [p for p in changed if p.startswith(("src/", "include/")) and p.endswith(decomment.CODE)]
    for path, found in added_comments(REPO, decomp_tip, code, renames).items():
        problems.append(f"COMMENT {path}: adds {len(found)} comment(s), first {found[0][:80]!r}; delete them "
                        "(only `// USA: <symbol>` region tags stay)")
    for path in changed:
        if path.startswith("src/"):
            gained = (len(codegen_pragmas("\n".join(plus(path)), path))
                      - len(codegen_pragmas("\n".join(minus(path)), path)))
            if gained > 0:
                problems.append(f"CODEGEN PRAGMA {path}: adds {gained}; a match never lands behind one "
                                f"(AGENTS.md rule 8): remove it and find what the source lacks")
        if path.startswith(("src/", "include/")):
            gained = sum(l.count("reinterpret_cast") for l in plus(path)) - \
                sum(l.count("reinterpret_cast") for l in minus(path))
            if gained > 0:
                problems.append(f"REINTERPRET-CAST {path}: adds {gained}; give the value the type it really has "
                                f"instead of casting it")
    if any(SYMBOLS.match(p) for p in changed):
        full, idents = upstream_names(published(REPO, kitpaths.UPSTREAM_URL, kitpaths.UPSTREAM_BRANCH))
        tails = usa_tails(decomp_tip)
        for path in changed:
            if not SYMBOLS.match(path):
                continue
            before = names(show(REPO, decomp_tip, path))
            for line in plus(path):
                name = line.split()[0] if line.strip() else ""
                if name and name not in before and not_upstream(name, full, idents) \
                        and not keeps_address(line, path, tails):
                    problems.append(f"NOT AN UPSTREAM NAME {name} in {path}: keep the default func_/data_ name, "
                                    "or rename it through naming/names.py ending in its USA address")
    for path in changed:
        m = SYMBOLS.match(path)
        if not m:
            continue
        removed = "\n".join(minus(path))
        gone = names(removed) - names(show(REPO, "HEAD", path))
        was_at = addrs(removed)
        now_named = {a: n for n, a in addrs(show(REPO, "HEAD", path)).items()}
        for region in regions:
            other = f"config/{region}/{m.group(2)}"
            if other != path:
                theirs = names(show(REPO, "HEAD", other))
                for name in sorted(gone & theirs):
                    renamed = now_named.get(was_at.get(name))
                    if renamed in theirs or signature_only(name, renamed):
                        continue
                    problems.append(f"HALF RENAME {name}: gone from {path}, still in {other}; rename it there too")
    return problems


def every_region(repo, sync=None):
    missing = [r for r in REGIONS if not os.path.isdir(os.path.join(repo, "extract", r))]
    if missing:
        return [f"NOT BUILT {r}: no extract/{r} in {repo}; place that region's base ROM as the decomp README says "
                f"and run python tools/configure.py {r}" for r in missing]
    dirty = git(repo, "status", "--porcelain", "--untracked-files=no", "--", "src", "include", "config").stdout
    if dirty.strip():
        return [f"UNCOMMITTED {line[3:]}: the pull request carries commits only; commit it or drop it"
                for line in dirty.splitlines()]
    if sync is None:
        import regionsync as sync
    here = os.getcwd()
    os.chdir(repo)
    problems = []
    try:
        for region, tool in sync.PORTS.items():
            sync.port(region, tool)
        sha1 = os.path.isfile("arm7_bios.bin")
        results = sync.green(REGIONS, sha1)
        for region in sync.PORTS:
            if not git(".", "diff", "--quiet", "--", f"config/{region}").returncode:
                continue
            if results[region][0]:
                problems.append(f"NOT PORTED {region}: the usa wiring ports to {region} and builds; run "
                                "python regionsync.py in the decomp and commit what it ports")
            git(".", "checkout", "HEAD", "--", f"config/{region}")
            if not results[region][0]:
                results.update(sync.green([region], sha1))
    finally:
        os.chdir(here)
    return problems + [f"RED {r}: " + " | ".join(results[r][1].strip().splitlines()[-3:])[-300:]
                       for r in REGIONS if not results[r][0]]


def hooked_target():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return None
    command = str(event.get("tool_input", {}).get("command", ""))
    action = re.search(r"\bgh\s+pr\s+(create|merge)\b", command)
    if not action:
        return None
    if "dqix-decomp-kit" in command:
        target = "kit"
    elif "dqix-decomp" in command:
        target = "decomp"
    else:
        cwd = os.path.abspath(event.get("cwd") or os.getcwd()).replace("\\", "/").lower()
        target = "decomp" if cwd.startswith(REPO.lower()) else "kit"
    if action.group(1) == "merge":
        return "land" if target == "decomp" else None
    return target


def main():
    hook = sys.argv[1:] == ["--hook"]
    if hook:
        target = hooked_target()
        if target is None:
            sys.exit(0)
        if target == "land":
            print("gh pr merge skips the strip, the region ports and the three-region build; "
                  "land decomp pull requests with: bash landpr.sh <number>...", file=sys.stderr)
            sys.exit(2)
    elif sys.argv[1:] in (["kit"], ["decomp"]):
        target = sys.argv[1]
    else:
        sys.exit(__doc__)
    problems, kit_tip, decomp_tip = staleness()
    problems += kit(kit_tip, decomp_tip) if target == "kit" else decomp(decomp_tip)
    if target == "decomp" and not problems and not os.environ.get("PRREADY_SKIP_BUILD"):
        problems += every_region(REPO)
    report = "\n".join(problems + [f"NOT READY: {len(problems)} problem(s)" if problems else "READY"])
    if hook:
        if problems:
            print(f"prready.py {target}: fix these before opening the pull request.\n{report}", file=sys.stderr)
            sys.exit(2)
        sys.exit(0)
    print(report)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
