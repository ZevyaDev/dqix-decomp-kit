"""The naming pass's ledger: what each plain name becomes, the evidence for it, and whether it landed.

    python naming/names.py add KEY STEM EVIDENCE... [--by WHO]
    python naming/names.py plain KEY WHY... [--by WHO]   keep a field, parameter or local plain: its uses do not
                                                   show what it holds
    python naming/names.py import FILE             JSON lines {key, stem, evidence: [...], by} ({key, plain: true,
                                                   evidence, by} keeps it plain), or the markdown `evidence`
                                                   prints (a pull request's body)
    python naming/names.py accept KEY...           proposed -> accepted (the audit passed)
    python naming/names.py reject KEY WHY
    python naming/names.py landed COMMIT KEY...    accepted -> landed, for rows a merged pull request landed
    python naming/names.py evidence COMMIT         markdown of the rows landed at COMMIT, for a pull request
    python naming/names.py check [DIR]             every accepted row not landed, against DIR
    python naming/names.py apply DIR               rename them in decomp tree DIR
    python naming/names.py show [KEY...]
    bash naming/namesland.sh [--dry] [--resume C]  apply in the integration tree, gate every region, publish;
                                                   --resume starts from C, the `Name N symbols` commit of a
                                                   refused landing of the same rows on the same tip

A key is the plain name in the tree (namerules.py): `func_ov012_021e4bc8`, `data_02101234`,
`Struct_020a1234`, `Struct_020a1234::unknown_34_`, `func_02012345::arg0`. The final name is the stem plus
the key's address or member offset. Parameter and local names need their function named in the same
batch or before. `check` and `land` refuse a batch (UNDECIDED) while a function in it has a plain
parameter, local or used field (`fields.py`), or a type in it a plain field some function uses, that no
row of the batch names or keeps plain. add, plain and import refuse a row naming/lint.py flags (LINT); check
and land flag the batch's. The ledger is $SP/names/ledger.jsonl; the last row for a key wins.
"""
import glob
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpaths
import namerules
import reservations

LEDGER = os.environ.get("DQIX_NAMES_LEDGER") or os.path.join(kitpaths.SP, "names", "ledger.jsonl")
SOURCE_EXT = (".c", ".cpp", ".h", ".hpp", ".inc", ".s")
TOKEN = re.compile(rb"[A-Za-z_][A-Za-z0-9_]*")
COMMENT = re.compile(rb"//[^\n]*|/\*.*?\*/", re.S)
PATH_EXT = re.compile(rb"\.(?:cpp|c|h|hpp|inc|s)\b")
SYMBOL_ADDR = re.compile(r"\baddr:0x([0-9a-fA-F]+)")
ALIAS = re.compile(rb"(?m)^[ \t]*#[ \t]*define[ \t]+((?:func|data)_\w+)[ \t]+((?:func|data)_\w+)[ \t]*\r?$")
OTHER_REGIONS = ("eur", "jpn")
REGION_TAG = re.compile(r"(?:^|_)(?:jpn|eur)_")
IDENT = re.compile(r"[A-Za-z_]\w*")
REGIONS = ("usa", "eur", "jpn")
PREPROC = re.compile(r"^[ \t]*#[ \t]*(if|ifdef|ifndef|elif|else|endif)\b(.*)$")
TYPE_WORDS = {"unsigned", "signed", "short", "long", "const", "volatile", "struct", "enum", "union"}
EMPTY_REGION = re.compile(rb"(?m)^[ \t]*#[ \t]*if(?:def[ \t]+(?:jpn|eur)|[ \t]+defined\((?:jpn|eur)\))"
                          rb"[ \t]*\r?\n[ \t]*#[ \t]*endif[^\n]*\n")


def rows():
    out = {}
    if os.path.isfile(LEDGER):
        with open(LEDGER, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    row = json.loads(line)
                    out[row["key"]] = row
    return out


def write(new_rows):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as fh:
        for row in new_rows:
            fh.write(json.dumps(row, sort_keys=True) + "\n")


def proposal(key, stem, evidence, by):
    kind, final = namerules.final(key, stem)
    evidence = [e for e in evidence if e.strip()]
    if not evidence:
        raise ValueError(f"{key}: no evidence")
    return {"key": key, "stem": stem, "final": final, "kind": kind, "evidence": evidence, "by": by,
            "status": "proposed", "t": time.strftime("%Y-%m-%dT%H:%M:%S")}


def plain_row(key, evidence, by):
    outer, sep, inner = key.partition("::")
    member = namerules.MEMBER.fullmatch(inner)
    if not sep or not (namerules.SLOT.fullmatch(inner) or member and member.group(1).startswith("unknown")):
        raise ValueError(f"{key}: only a plain field, parameter or local can be kept plain")
    evidence = [e for e in evidence if e.strip()]
    if not evidence:
        raise ValueError(f"{key}: no reason")
    return {"key": key, "stem": None, "final": inner, "kind": "plain", "evidence": evidence, "by": by,
            "status": "proposed", "t": time.strftime("%Y-%m-%dT%H:%M:%S")}


def row_of(r, by):
    if r.get("plain"):
        return plain_row(r["key"], r.get("evidence", []), r.get("by", by))
    return proposal(r["key"], r["stem"], r.get("evidence", []), r.get("by", by))


def revision(row, ledger):
    old = ledger.get(row["key"])
    if not old or old.get("kind") == "plain" or (old["status"] != "landed" and not old.get("was")):
        return row
    was = old["final"] if old["status"] == "landed" else old["was"]
    if was == row["final"]:
        raise ValueError(f"{row['key']}: already landed as {was}")
    return dict(row, was=was)


def stem_of(key, final):
    if "::" not in key and not REGION_TAG.search(key):
        final = re.sub(r"_(?:jpn|eur)_(?=[0-9a-f]{8}(?:_|$))", "_", final)
    parts = final.split("_")
    for n in range(len(parts), 0, -1):
        stem = "_".join(parts[:n])
        try:
            if namerules.final(key, stem)[1] == final:
                return stem
        except ValueError:
            pass
    raise ValueError(f"{key}: {final} is not a name form of it")


def evidence_rows(text):
    out, row = [], None
    for line in text.splitlines():
        head = re.match(r"- `([^`]+)` -> `([^`]+)`\s*$", line)
        kept = re.match(r"- `([^`]+)` stays plain\s*$", line)
        if head:
            row = {"key": head.group(1), "stem": stem_of(head.group(1), head.group(2)), "evidence": []}
            out.append(row)
        elif kept:
            row = {"key": kept.group(1), "plain": True, "evidence": []}
            out.append(row)
        elif row and line.startswith("  - "):
            row["evidence"].append(line[4:])
    return out


def read_rows(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if re.search(r"(?m)^- `[^`]+` (?:-> `|stays plain)", text):
        return evidence_rows(text)
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def landed_row(key, final):
    found = None
    with open(LEDGER, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                row = json.loads(line)
                if row["key"] == key and row["status"] == "landed" and row["final"] == final:
                    found = row
    if found is None:
        raise ValueError(f"{key}: no landed row named {final}")
    return found


def restate(changes, status, **extra):
    ledger, now = rows(), time.strftime("%Y-%m-%dT%H:%M:%S")
    new = [{**ledger[key], "status": status, "t": now, **extra, **change} for key, change in changes.items()]
    write(new)
    return new


def tree_files(tree):
    for top in ("src", "include"):
        for folder, _, names in os.walk(os.path.join(tree, top)):
            for name in names:
                if name.endswith(SOURCE_EXT):
                    yield os.path.join(folder, name)
    for folder, _, names in os.walk(os.path.join(tree, "config")):
        for name in names:
            if name == "symbols.txt":
                yield os.path.join(folder, name)


def tree_tokens(tree):
    found = set()
    for path in tree_files(tree):
        with open(path, "rb") as fh:
            data = fh.read()
        found.update(TOKEN.findall(data))
    return found


def landed_globals(ledger):
    return {r["key"]: r["final"] if r["status"] == "landed" else r["was"] for r in ledger.values()
            if "::" not in r["key"] and (r["status"] == "landed" or r.get("was"))}


def current(key, moved):
    outer, sep, inner = key.partition("::")
    return f"{moved.get(outer, outer)}{sep}{inner}"


def tree_key(row, moved):
    key = current(row["key"], moved)
    if "::" in key and row.get("was"):
        return f"{key.partition('::')[0]}::{row['was']}"
    return key


def batch(ledger):
    return [r for r in ledger.values() if r["status"] == "accepted"]


def upstream_files(tree):
    import gitread
    import subprocess
    git = ["git", "-C", tree]
    if subprocess.run(git + ["rev-parse", "--git-dir"], capture_output=True).returncode:
        return {}
    if subprocess.run(git + ["fetch", "-q", kitpaths.UPSTREAM_URL, kitpaths.UPSTREAM_BRANCH]).returncode:
        sys.exit(f"FETCH FAILED {kitpaths.UPSTREAM_URL} {kitpaths.UPSTREAM_BRANCH}")
    listed = subprocess.run(git + ["ls-tree", "-r", "--name-only", "FETCH_HEAD", "--", "src", "include"],
                            capture_output=True, text=True, check=True).stdout
    texts = gitread.blobs(tree, [f"FETCH_HEAD:{p}" for p in listed.split()])
    return {spec.partition(":")[2]: text for spec, text in texts.items()}


def upstream_callers(tree, keys, files):
    want = {}
    for key in keys:
        outer, _, inner = key.partition("::")
        want.setdefault(outer.encode(), set()).add(inner.encode())
    out = []
    for rel, text in sorted(files.items()):
        if os.path.isfile(os.path.join(tree, rel)):
            own = set(TOKEN.findall(ALIAS.sub(rb"#define \1", COMMENT.sub(b" ", text.encode()))))
            for outer in sorted(own & want.keys()):
                if want[outer] & (own | {b""}):
                    out.append(f"UPSTREAM CALLER {outer.decode()}: upstream's {rel} uses it by this name")
    return out


def problems(tree, ledger, todo, upstream=None):
    moved = landed_globals(ledger)
    tokens = tree_tokens(tree)
    out, finals = [], {}
    files = upstream_files(tree) if upstream is None else upstream
    renaming = [r for r in todo if r["kind"] != "plain"]
    out += upstream_callers(tree, sorted({tree_key(r, moved) for r in renaming}), files)
    named_now = {r["key"] for r in todo if r["kind"] == "func"}
    for r in todo:
        key = tree_key(r, moved)
        outer, _, inner = key.partition("::")
        if outer.encode() not in tokens or (r.get("was") and inner and inner.encode() not in tokens):
            out.append(f"NOT IN TREE {r['key']}")
        if "::" not in key:
            if r["final"].encode() in tokens:
                out.append(f"TAKEN {r['key']}: {r['final']} already exists")
            if r["final"] in finals:
                out.append(f"DUPLICATE {r['key']} and {finals[r['final']]}: both {r['final']}")
            finals[r["final"]] = r["key"]
        elif r["kind"] == "local":
            fn = r["key"].partition("::")[0]
            if namerules.DEFAULT.fullmatch(fn) and fn not in named_now and fn not in moved:
                out.append(f"UNNAMED FUNCTION {r['key']}: name {fn} in the same batch")
    return out


def undecided(tree, ledger, todo, census=None):
    import fields
    census = fields.census(tree) if census is None else census
    moved = landed_globals(ledger)
    decided = {current(k, moved) for k, r in ledger.items() if "::" in k and (
        r["status"] == "accepted" or r["status"] == "landed" and r.get("kind") == "plain")}
    out = []
    for r in todo:
        if r["kind"] == "func":
            info = census.function(tree_key(r, moved))
            need = [current(f"{r['key']}::{s}", moved) for s in info["slots"]]
            need += [f"{t}::{f}" for t, f in info["fields"] if fields.PLAIN.fullmatch(f)]
        elif r["kind"] == "type" and tree_key(r, moved) in census:
            t = census[tree_key(r, moved)]
            need = [f"{t.name}::{f}" for f in t.plain() if t.field_users.get(f)]
        else:
            continue
        missing = sorted(set(need) - decided)
        if missing:
            out.append(f"UNDECIDED {r['key']}: {' '.join(missing)} (name each, or names.py plain KEY WHY)")
    return out


def mangled_pattern(mapping):
    alts = b"|".join(re.escape(k) for k in sorted(mapping, key=len, reverse=True))
    return re.compile(rb"([0-9]+)(" + alts + rb")")


def renamer(mapping):
    mapping = {k.encode(): v.encode() for k, v in mapping.items()}
    mangled = mangled_pattern(mapping) if mapping else None

    def in_mangled(m):
        digits, ident = m.group(1), m.group(2)
        length = str(len(ident)).encode()
        if not digits.endswith(length):
            return m.group(0)
        new = mapping[ident]
        return digits[:-len(length)] + str(len(new)).encode() + new

    def rename(data):
        def token(m):
            tok = m.group(0)
            if tok.startswith(b"_Z"):
                return mangled.sub(in_mangled, tok)
            new = mapping.get(tok)
            if new is None or PATH_EXT.match(data, m.end()):
                return tok
            return new
        return TOKEN.sub(token, data) if mapping else data
    return rename


def rename_globals(tree, mapping):
    if not mapping:
        return []
    rename = renamer(mapping)
    changed = []
    for path in tree_files(tree):
        with open(path, "rb") as fh:
            data = fh.read()
        new_data = rename(data)
        if new_data != data:
            with open(path, "wb") as fh:
                fh.write(new_data)
            changed.append(os.path.relpath(path, tree).replace("\\", "/"))
    return changed


def region_symbols(tree, region):
    out = {}
    for path in glob.glob(f"{tree}/config/{region}/arm9/**/symbols.txt", recursive=True):
        m = re.search(r"overlays[\\/](ov\d{3})", path)
        module = m.group(1) if m else "main"
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                a = SYMBOL_ADDR.search(line)
                if a and line.strip():
                    out.setdefault(namerules.own_ident(line.split()[0]), (module, int(a.group(1), 16)))
    return out


def define_aliases(tree):
    out = {}
    for path in tree_files(tree):
        if path.endswith("symbols.txt"):
            continue
        with open(path, "rb") as fh:
            for m in ALIAS.finditer(fh.read()):
                out.setdefault(m.group(1).decode(), set()).add(m.group(2).decode())
    return out


def localized(tree, todo):
    usa = region_symbols(tree, "usa")
    others = {region: region_symbols(tree, region) for region in OTHER_REGIONS}
    out = []
    for r in todo:
        m = namerules.DEFAULT.fullmatch(r["key"])
        name = r.get("was") or r["key"]
        if m and m.group(1) in ("func", "data") and name not in usa and not REGION_TAG.search(m.group(2)):
            only = [region for region in OTHER_REGIONS if name in others[region]]
            if len(only) == 1:
                ov = re.match(r"ov\d{3}_", m.group(2))
                head = ov.group(0) if ov else ""
                r = dict(r, final=f"{r['stem']}_{head}{only[0]}_{m.group(2)[len(head):]}{m.group(3)}")
        out.append(r)
    return out


def drop_aliases(tree, pairs):
    if not pairs:
        return []
    lines = [re.compile(rb"(?m)^[ \t]*#[ \t]*define[ \t]+" + re.escape(key.encode()) + rb"[ \t]+"
                        + re.escape(alias.encode()) + rb"[ \t]*\r?\n") for key, alias in pairs]
    changed = []
    for path in tree_files(tree):
        if path.endswith("symbols.txt"):
            continue
        with open(path, "rb") as fh:
            data = fh.read()
        new = data
        for (key, _), line in zip(pairs, lines):
            new, dropped = line.subn(b"", new)
            word = re.escape(key.encode())
            if dropped and not re.search(rb"(?m)^[ \t]*#[ \t]*define[ \t]+" + word + rb"\b", new):
                new = re.sub(rb"(?m)^[ \t]*#[ \t]*undef[ \t]+" + word + rb"[ \t]*\r?\n", b"", new)
        if new != data:
            new = EMPTY_REGION.sub(b"", new)
            with open(path, "wb") as fh:
                fh.write(new)
            changed.append(os.path.relpath(path, tree).replace("\\", "/"))
    return changed


def parameter_types(params):
    out = []
    for p in params.decode(errors="replace").split(","):
        words = p.replace("*", " * ").replace("&", " & ").split()
        if len(words) > 1 and IDENT.fullmatch(words[-1]) and words[-2] not in TYPE_WORDS:
            words = words[:-1]
        out.append(" ".join(words))
    return [] if out in ([""], ["void"]) else out


def condition(keyword, text):
    text = text.strip()
    if keyword in ("ifdef", "ifndef"):
        if text not in REGIONS:
            return None
        return {text} if keyword == "ifdef" else set(REGIONS) - {text}
    expr = re.sub(r"defined\s*\(\s*(\w+)\s*\)|defined\s+(\w+)", lambda m: f"_{m.group(1) or m.group(2)}_", text)
    expr = expr.replace("||", " or ").replace("&&", " and ").replace("!", " not ")
    if not re.fullmatch(r"(?:\s|\(|\)|or|and|not|_(?:usa|eur|jpn)_)*", expr):
        return None
    try:
        return {r for r in REGIONS if eval(expr, {}, {f"_{x}_": x == r for x in REGIONS})}
    except SyntaxError:
        return None


def line_regions(data):
    out, stack, cur = [], [], set(REGIONS)
    for line in data.decode(errors="replace").split("\n"):
        m = PREPROC.match(line)
        if m:
            keyword, rest = m.group(1), m.group(2)
            if keyword in ("if", "ifdef", "ifndef"):
                s = condition(keyword, rest)
                stack.append((cur, None if s is None else set(s)))
                cur = cur if s is None else cur & s
            elif stack and keyword == "elif":
                parent, taken = stack[-1]
                s = condition("if", rest)
                stack[-1] = (parent, None if s is None or taken is None else taken | s)
                cur = parent if s is None or taken is None else parent & (s - taken)
            elif stack and keyword == "else":
                parent, taken = stack[-1]
                cur = parent if taken is None else parent - taken
            elif stack and keyword == "endif":
                cur = stack.pop()[0]
        out.append(cur)
    return out


def declarations(data, name, regions):
    pattern = rb"(?m)^[ \t]*extern\b([^;{\n]*?)\b" + re.escape(name.encode()) + rb"[ \t]*\(([^)]*)\)"
    return [((return_type(m.group(1)), *parameter_types(m.group(2))), regions[data.count(b"\n", 0, m.start())])
            for m in re.finditer(pattern, data)]


def return_type(text):
    words = text.decode(errors="replace").replace('"C"', " ").replace("*", " * ").split()
    return " ".join(w for w in words if w not in ("static", "inline", "ARM", "THUMB"))


def signature_clashes(tree, pairs):
    out = []
    for path in tree_files(tree) if pairs else ():
        if path.endswith("symbols.txt"):
            continue
        with open(path, "rb") as fh:
            data = fh.read()
        regions = None
        for key, alias in pairs:
            if key.encode() in data and alias.encode() in data:
                regions = regions or line_regions(data)
                mine, theirs = declarations(data, key, regions), declarations(data, alias, regions)
                if any(r in a and r in b and sa != sb for r in REGIONS for sa, a in mine for sb, b in theirs):
                    rel = os.path.relpath(path, tree).replace("\\", "/")
                    out.append(f"ALIAS SIGNATURE {key}: its region alias {alias} is declared with another "
                               f"signature in {rel}")
    return out


def header_clashes(tree, pairs):
    wanted = {name.encode(): pair for pair in pairs for name in pair}
    shared, own = {}, {}
    for path in tree_files(tree) if pairs else ():
        if path.endswith("symbols.txt"):
            continue
        with open(path, "rb") as fh:
            data = fh.read()
        here = {wanted[w] for w in wanted.keys() & set(TOKEN.findall(data))}
        regions = line_regions(data) if here else None
        rel = os.path.relpath(path, tree).replace("\\", "/")
        for key, alias in here:
            macro = [b"#define", key.encode(), alias.encode()]
            lines = enumerate(data.split(b"\n"))
            renamed = set().union(*(regions[n] for n, line in lines if line.split()[:3] == macro))
            for params, where in declarations(data, alias, regions):
                for region in where & set(OTHER_REGIONS):
                    own.setdefault((key, alias, region), set()).add(len(params) - 1)
            for params, where in declarations(data, key, regions):
                for region in where & renamed:
                    own.setdefault((key, alias, region), set()).add(len(params) - 1)
                for region in where - renamed if path.endswith((".h", ".hpp")) else ():
                    shared.setdefault((key, alias, region), {})[len(params) - 1] = rel
    return [f"ALIAS SIGNATURE {key}: {rel} declares it with {count} parameter(s) in {region} too, where its alias "
            f"{alias} takes {'/'.join(map(str, sorted(own[key, alias, region])))}"
            for (key, alias, region), counts in sorted(shared.items()) for count, rel in counts.items()
            if own.get((key, alias, region), {count}) != {count}]


def region_homonyms(tree, keys):
    found ={key: [] for key in keys if key.startswith("func_")}
    homes = {region: region_symbols(tree, region) for region in OTHER_REGIONS}
    for path in tree_files(tree) if found else ():
        if path.endswith("symbols.txt"):
            continue
        with open(path, "rb") as fh:
            data = fh.read()
        regions = None
        for key, seen in found.items():
            if key.encode() in data:
                regions = regions or line_regions(data)
                rel = os.path.relpath(path, tree).replace("\\", "/")
                seen += [(len(params) - 1, where, rel) for params, where in declarations(data, key, regions)]
    out = []
    for key, seen in found.items():
        usa = {n for n, where, _ in seen if "usa" in where}
        own = {region for region in OTHER_REGIONS
               if homes[region].get(key, ("", 0))[1] == int(namerules.address_of(key)[-8:], 16)}
        for n, where, rel in seen:
            if usa and "usa" not in where and where & own and n not in usa:
                out.append(f"REGION HOMONYM {key}: {'/'.join(sorted(where))} declares a {n}-argument {key} "
                           f"in {rel}; USA's takes {'/'.join(map(str, sorted(usa)))}")
                break
    return out


def alias_plan(tree, mapping):
    usa = region_symbols(tree, "usa")
    aliases = define_aliases(tree)
    collapse, misses = {}, []
    targets = {}
    for name, names in aliases.items():
        for alias in names:
            targets.setdefault(alias, set()).add(name)
    others = {region: region_symbols(tree, region) for region in OTHER_REGIONS}
    for key, final in mapping.items():
        for other in sorted(targets.get(key, set()) - {key}):
            misses.append(f"ALIAS TARGET {key}: it is {other}'s region alias, so that region's {other} "
                          f"would take this name")
        for alias in sorted(aliases.get(key, ())):
            both = [region for region in OTHER_REGIONS if key in others[region] and alias in others[region]]
            if alias in usa:
                misses.append(f"ALIAS COLLIDES {key}: its region alias {alias} is also a USA name")
            elif both:
                misses.append(f"ALIAS DUPLICATE {key}: {'/'.join(both)} has both {key} and its alias {alias}, "
                              f"two functions that would share one name")
            else:
                collapse[(key, alias)] = final
    clashes = signature_clashes(tree, list(collapse)) + header_clashes(tree, list(collapse))
    return collapse, misses + clashes + region_homonyms(tree, list(mapping))


def apply(tree, ledger, todo):
    import plainnames
    todo = [r for r in todo if r["kind"] != "plain"]
    moved = landed_globals(ledger)
    scoped = {tree_key(r, moved): r["final"] for r in todo if "::" in r["key"]}
    mapping = {current(r["key"], moved): r["final"] for r in todo if "::" not in r["key"]}
    collapse, misses = alias_plan(tree, mapping)
    if misses:
        return [], misses
    changed = []
    if scoped:
        changed, misses = plainnames.rename_scoped(tree, scoped)
    changed = set(changed) | set(drop_aliases(tree, collapse))
    changed |= set(rename_globals(tree, {**mapping, **{alias: final for (_, alias), final in collapse.items()}}))
    return sorted(changed), misses + plainnames.redefined(tree, sorted(changed))


def linter(tree, ledger):
    import lint
    return lint.Linter(tree, moved=landed_globals(ledger))


def lint_rows(new, tree, ledger):
    check = linter(tree, ledger)
    return [f"LINT {problem}" for r in new for problem in check.row(r)]


def held_by_others(todo):
    by = {r["key"]: r.get("by") for r in todo}
    return {key: owner for key, owner in reservations.taken_by_others(list(by)).items() if owner[1] != by[key]}


def resumable(tree, tip, commit, count, ledger_time):
    import landpr
    code, out = landpr.git(tree, "log", "-1", "--format=%P%n%ct%n%s", commit)
    if code:
        return f"--resume {commit}: no such commit"
    parent, when, subject = out.strip().splitlines()
    if parent != tip:
        return f"--resume {commit}: not made on the tip {tip[:9]}"
    if subject != f"Name {count} symbols":
        return f"--resume {commit}: {subject!r} is not this batch of {count}"
    if ledger_time > int(when):
        return f"--resume {commit}: the ledger changed after it"
    return None


def land(dry=False, resume=None):
    import landpr
    ledger = rows()
    todo = batch(ledger)
    if not todo:
        print("nothing accepted")
        return
    kitpaths.confine()
    kit = kitpaths.KIT
    code, out = landpr.run(kit, sys.executable, f"{kit}/integ_tree.py", "sync")
    if code:
        landpr.refuse(f"integ_tree.py sync: {out.strip()[-200:]}")
    tree = out.strip().splitlines()[-1]
    os.chdir(tree)
    tip = landpr.fetch(tree, landpr.BRANCH)
    landpr.git(tree, "checkout", "-q", "-f", "--detach", tip)
    landpr.UNDO.append((tree, tip))
    todo = localized(tree, todo)
    count = sum(r["kind"] != "plain" for r in todo)
    if resume:
        bad = resumable(tree, tip, resume, count, os.path.getmtime(LEDGER))
        found = [bad] if bad else []
    else:
        found = problems(tree, ledger, todo) + undecided(tree, ledger, todo) + lint_rows(todo, tree, ledger)
    try:
        held = held_by_others(todo)
    except (RuntimeError, OSError) as e:
        landpr.refuse(f"reservations not checked: {e}")
    found += [f"HELD {key}: {ref} ({owner})" for key, (ref, owner) in sorted(held.items())]
    if found:
        landpr.refuse("\n".join(found))
    if resume:
        landpr.git(tree, "checkout", "-q", "-f", "--detach", resume)
        changed = landpr.git(tree, "diff", "--name-only", tip, "HEAD")[1].split()
    else:
        changed, misses = apply(tree, ledger, todo)
        if misses:
            landpr.refuse("\n".join(f"UNRESOLVED {m}" for m in misses))
        landpr.git(tree, "add", "--", "src", "include", "config")
        landpr.git(tree, "commit", "-q", "-m", f"Name {count} symbols")
    landpr.plain_names(tree, tip)
    moved = landed_globals(ledger)
    renames = os.path.join(os.path.dirname(LEDGER), "renames.json")
    with open(renames, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({current(r["key"], moved): r["final"] for r in todo if "::" not in r["key"]}, fh)
    code, out = landpr.run(kit, sys.executable, f"{kit}/prready.py", "decomp",
                           env=dict(os.environ, DQIX_REPO=tree, PRREADY_RENAMES=renames, PRREADY_SKIP_BUILD="1"))
    if code:
        landpr.refuse(f"prready.py decomp:\n{out.strip()}")
    landpr.build_every_region(tree)
    if dry:
        landpr.git(tree, "checkout", "-q", "-f", "--detach", tip)
        print(f"GREEN {len(todo)} name(s) in {len(changed)} file(s); --dry: nothing published")
        return
    code, out = landpr.run(kit, sys.executable, f"{kit}/integ_tree.py", "publish")
    if code not in (0, 2):
        landpr.refuse(f"integ_tree.py publish: {out.strip()[-300:]}")
    head = landpr.git(tree, "rev-parse", "--short", "HEAD")[1].strip()
    pooled = landpr.run(kit, sys.executable, f"{kit}/pad/repool.py", "--apply", "--rev", tip)[1].strip()
    print("pools: " + (pooled.splitlines() or [""])[-1])
    restate({r["key"]: {"final": r["final"]} for r in todo}, "landed", commit=head)
    print(f"LANDED {len(todo)} name(s) in {len(changed)} file(s) at {head}")


def main():
    args = sys.argv[1:]
    by = "?"
    if "--by" in args:
        i = args.index("--by")
        by, args = args[i + 1], args[:i] + args[i + 2:]
    if not args:
        sys.exit(__doc__)
    cmd, args = args[0], args[1:]
    if cmd in ("add", "plain") and len(args) >= (3 if cmd == "add" else 2):
        ledger = rows()
        row = revision(proposal(args[0], args[1], args[2:], by), ledger) if cmd == "add" else \
            plain_row(args[0], args[1:], by)
        bad = lint_rows([row], kitpaths.REPO, ledger)
        if bad:
            sys.exit("\n".join(bad))
        write([row])
    elif cmd == "import" and len(args) == 1:
        new, bad, ledger = [], [], rows()
        for r in read_rows(args[0]):
            try:
                new.append(revision(row_of(r, by), ledger))
            except (ValueError, KeyError) as e:
                bad.append(f"BAD {e}")
        check = linter(kitpaths.REPO, ledger)
        flagged = {r["key"]: check.row(r) for r in new}
        bad += [f"LINT {problem}" for key in flagged for problem in flagged[key]]
        new = [r for r in new if not flagged[r["key"]]]
        try:
            held = reservations.taken_by_others([r["key"] for r in new], by)
        except (RuntimeError, OSError) as e:
            held = {}
            print(f"WARN reservations not checked ({e})")
        bad += [f"HELD {key}: {ref} ({owner})" for key, (ref, owner) in sorted(held.items())]
        new = [r for r in new if r["key"] not in held]
        write(new)
        print("\n".join(bad + [f"{len(new)} proposed"]))
        sys.exit(1 if bad else 0)
    elif cmd == "accept" and args:
        ledger = rows()
        for key in args:
            if ledger.get(key, {}).get("status") != "proposed":
                sys.exit(f"{key}: not proposed")
        restate({key: {} for key in args}, "accepted")
    elif cmd == "landed" and len(args) >= 2:
        ledger = rows()
        for key in args[1:]:
            if ledger.get(key, {}).get("status") != "accepted":
                sys.exit(f"{key}: not accepted")
        restate({key: {} for key in args[1:]}, "landed", commit=args[0])
    elif cmd == "reject" and len(args) == 2:
        row = restate({args[0]: {}}, "rejected", why=args[1])[0]
        if row.get("was"):
            write([dict(landed_row(args[0], row["was"]), t=time.strftime("%Y-%m-%dT%H:%M:%S"))])
    elif cmd in ("check", "apply"):
        tree = os.path.abspath(args[0] if args else kitpaths.REPO)
        ledger = rows()
        todo = localized(tree, batch(ledger))
        found = problems(tree, ledger, todo)
        if cmd == "check":
            moved = landed_globals(ledger)
            found += alias_plan(tree, {current(r["key"], moved): r["final"] for r in todo if "::" not in r["key"]})[1]
            found += undecided(tree, ledger, todo)
            found += lint_rows(todo, tree, ledger)
        if cmd == "apply" and not found:
            changed, misses = apply(tree, ledger, todo)
            found = [f"UNRESOLVED {m}" for m in misses]
            print(f"{len(todo)} name(s), {len(changed)} file(s) changed")
        print("\n".join(found) if found else f"OK {len(todo)} accepted")
        sys.exit(1 if found else 0)
    elif cmd == "land" and [a for a in args if a != "--dry"][::2] in ([], ["--resume"]):
        rest = [a for a in args if a != "--dry"]
        if len(rest) == 1:
            sys.exit("--resume needs a commit")
        land(dry="--dry" in args, resume=rest[1] if rest else None)
    elif cmd == "show":
        ledger = rows()
        for r in ledger.values():
            if not args or r["key"] in args:
                print(f"{r['status']:9} {r['key']} -> {r['final']}  [{'; '.join(r['evidence'])}]")
    elif cmd == "evidence" and len(args) == 1:
        landed = [r for r in rows().values() if r["status"] == "landed" and r.get("commit")
                  and (r["commit"].startswith(args[0]) or args[0].startswith(r["commit"]))]
        if not landed:
            sys.exit(f"no row landed at {args[0]}")
        for r in landed:
            print(f"- `{r['key']}` stays plain" if r.get("kind") == "plain" else f"- `{r['key']}` -> `{r['final']}`")
            print("\n".join(f"  - {item}" for item in r["evidence"]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
