import os as _kpos, sys as _kpsys
_kpsys.path.insert(0, _kpos.path.dirname(_kpos.path.dirname(_kpos.path.abspath(__file__))))
import kitpaths as _kp
import argparse
import glob
import os
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import addrname
import gitread
import mechclean

REPO = _kp.REPO
SP = _kp.SP
KIT = _kp.KIT
POOLS = ["attempts", "clsbest", "quarantine", "wip"] + sorted(
    os.path.basename(p) for p in glob.glob(SP + "/hold*"))
SYM = re.compile(r"(\S+) kind:(\w+)\S* addr:0x([0-9a-fA-F]{8})")
TAG = re.compile(r"\s*//\s*(?:SCRATCH-)?USA:")
IDENT = re.compile(r"\b[A-Za-z_]\w*")
KEYWORD = {"return", "if", "while", "for", "switch", "else", "do", "case", "sizeof", "goto"}
BUILTIN = {"unsigned", "signed", "char", "short", "int", "long", "void", "float", "double", "bool"}
DECL = re.compile(r"^\s*(?:extern\s+\"C\"\s+)?(?:static\s+|inline\s+)*"
                  r"([A-Za-z_][\w\s\*&:<>]*?[\s\*&])([A-Za-z_]\w*)\s*\(([^;{}]*)\)\s*;")


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True,
                          encoding="utf-8", errors="ignore").stdout


def functions(rev):
    out = {}
    paths = [p for p in git("ls-tree", "-r", "--name-only", rev, "config/usa/arm9").split() if p.endswith("symbols.txt")]
    texts = gitread.blobs(REPO, ["%s:%s" % (rev, p) for p in paths])
    for path in paths:
        m = re.search(r"/ov(\d+)/", path)
        for line in texts.get("%s:%s" % (rev, path), "").splitlines():
            s = SYM.match(line)
            if s and s.group(2) == "function":
                out[(m.group(1) if m else "main", int(s.group(3), 16))] = s.group(1)
    return out


def plain(sym):
    m = re.match(r"_Z(\d+)", sym)
    if m:
        return sym[m.end():m.end() + int(m.group(1))]
    return None if sym.startswith("_Z") else sym


def nested(sym):
    if not sym.startswith("_ZN"):
        return None
    i, parts = 4 if sym[3:4] == "K" else 3, []
    while i < len(sym) and sym[i].isdigit():
        n = re.match(r"\d+", sym[i:]).group()
        i += len(n)
        parts.append(sym[i:i + int(n)])
        i += int(n)
    return parts if len(parts) >= 2 and sym[i:i + 1] == "E" else None


def declares_member(text, cls, name):
    m = re.search(r"\b(?:struct|class)\s+%s\b[^;{]*\{" % re.escape(cls), text)
    if not m:
        return False
    depth, k = 0, m.end() - 1
    while k < len(text):
        depth += (text[k] == "{") - (text[k] == "}")
        k += 1
        if depth == 0:
            break
    return bool(re.search(r"\b%s\s*\(" % re.escape(name), text[m.end():k]))


def headers(rev):
    paths = [p for p in git("ls-tree", "-r", "--name-only", rev, "include").split() if p.endswith((".h", ".hpp"))]
    texts = gitread.blobs(REPO, ["%s:%s" % (rev, p) for p in paths])
    return {p: texts.get("%s:%s" % (rev, p), "") for p in paths}


def type_names(texts):
    names = set()
    for t in texts:
        names.update(re.findall(r"\b(?:struct|class|union|enum)\s+([A-Za-z_]\w*)\s*(?::[^{;]*)?\{", t))
        names.update(re.findall(r"\}\s*([A-Za-z_]\w*)\s*;", t))
        names.update(re.findall(r"\btypedef\b[^;{]*?\b([A-Za-z_]\w*)\s*;", t))
    return names


def prototypes(texts):
    out = {}
    for t in texts:
        for line in t.splitlines():
            m = DECL.match(line)
            if m and m.group(1).strip().split()[-1].strip("*&") not in KEYWORD:
                out.setdefault(m.group(2), (m.group(1).strip(), m.group(3).strip()))
    return out


def definition(text, t):
    m = re.search(r"^[ \t]*struct\s+%s\s*\{" % re.escape(t), text, re.M)
    if not m:
        return None
    depth, k = 0, m.end() - 1
    while k < len(text):
        depth += (text[k] == "{") - (text[k] == "}")
        k += 1
        if depth == 0:
            break
    body = re.sub(r"/\*.*?\*/|//[^\n]*", "", text[m.start():text.find(";", k) + 1], flags=re.S)
    for line in body.split("\n")[1:-1]:
        f = re.match(r"\s*(?:struct\s+|const\s+|volatile\s+)*([A-Za-z_]\w*)\s*(\*?)", line)
        if f and f.group(1) not in BUILTIN and not f.group(2):
            return None
    return "\n".join(ln.rstrip() for ln in body.strip().split("\n"))


def build(rev):
    old, new = functions(rev), functions("HEAD")
    ren = {old[k]: new[k] for k in old if k in new and old[k] != new[k]}
    spell = dict(ren)
    ident = addrname.ident
    shared = Counter([ident(s) for s in old.values()] + [ident(new[k]) for k in new if k not in old])
    current = set(new.values())
    retypes = {}
    mechclean.demangle_all(list(ren) + list(ren.values()))
    for o, n in ren.items():
        p = ident(o)
        if p == o or shared[p] != 1 or p in current:
            continue
        spell.setdefault(p, n)
        if p == ident(n):
            was, now = mechclean.demangle(o), mechclean.demangle(n)
            differ = [a + b for a, b in zip(was[1], now[1]) if mechclean.norm_type(a) != mechclean.norm_type(b)] \
                if was and now and len(was[1]) == len(now[1]) else ["*"]
            if not any("*" in t or "&" in t for t in differ):
                qual = now[0].rsplit("::", 1)[0] if "::" in now[0] else None
                retypes[o] = (n, qual, p, was[1], now[1])
    oh, nh = headers(rev), headers("HEAD")
    changed = [p for p in oh if oh[p] != nh.get(p)]
    protos = prototypes(oh[p] for p in changed)
    gone = type_names(oh[p] for p in changed) - type_names(nh.values())
    defs = {}
    for p in changed:
        for t in gone:
            d = definition(oh[p], t)
            if d:
                defs.setdefault(t, d)
    moved = {}
    for line in git("diff", "-M", "--name-status", rev, "HEAD", "--", "include").splitlines():
        f = line.split("\t")
        if f[0].startswith("R") and len(f) == 3:
            moved[f[1][len("include/"):]] = f[2][len("include/"):]
    return spell, protos, gone, moved, defs, retypes


def _declares(line, sym):
    m = re.match(r"^(.*?)\b%s\s*\(" % re.escape(sym), line)
    if not m or not line.strip().endswith(";"):
        return False
    lead = m.group(1)
    return (bool(lead.strip()) and not (set(lead) & set("=(:;,{}?!<>+-/%|^~"))
            and not any(tok.strip("*&") in KEYWORD for tok in lead.split()))


def _defines_extern_c(text, sym):
    return re.search(r'^[ \t]*extern\s+"C"\s+[A-Za-z_][\w \t\*&:<>]*?[ \t\*&]%s\s*\([^;{}()]*\)\s*\{'
                     % re.escape(sym), text, re.M)


def force_extern_c(text, sym, cxx):
    if not cxx:
        return text
    out = []
    for line in text.split("\n"):
        if _declares(line, sym) and 'extern "C"' not in line:
            line = re.sub(r"^(\s*)", r'\1extern "C" ', line)
        out.append(line)
    return "\n".join(out)


def insert_after_includes(text, block):
    lines = text.split("\n")
    last = max((i for i, ln in enumerate(lines) if re.match(r"\s*#\s*include\b", ln)), default=-1)
    lines[last + 1:last + 1] = block
    return "\n".join(lines)


def member_only(text, w):
    return all(re.search(r"(?:->|\.|::)\s*$", text[:m.start()])
               for m in re.finditer(r"\b%s\b" % re.escape(w), text))


def in_c_block(text, pos):
    for m in re.finditer(r'extern\s+"C"\s*\{', text):
        depth, k = 0, m.end() - 1
        while k < len(text):
            depth += (text[k] == "{") - (text[k] == "}")
            k += 1
            if depth == 0:
                break
        if m.end() <= pos < k:
            return True
    return False


def to_cxx(text, sym):
    lines = text.split("\n")
    at = 0
    for k, ln in enumerate(lines):
        if _declares(ln, sym):
            if in_c_block(text, at):
                return None
            lines[k] = re.sub(r'\bextern\s+"C"\s+', "", ln, count=1)
        at += len(ln) + 1
    return "\n".join(lines)


def rewrite(text, cxx, spell, protos, gone, moved, defs, retypes=None):
    orig = text
    for o, n in moved.items():
        text = re.sub(r'(#\s*include\s*[<"])%s([>"])' % re.escape(o), r"\g<1>%s\2" % n, text)
    for name, info in (retypes or {}).items():
        if name in text or info[2] in text:
            text = addrname.retype(text, name, info)
    found = set(IDENT.findall(text)) & spell.keys()
    defined = {w for w in found
               if re.search(r"^[ \t]*[A-Za-z_][\w \t\*&:<>]*?[ \t\*&]%s\s*\([^;{}()]*\)\s*(?:const\s*)?\{"
                            % re.escape(w), text, re.M)}
    linked = {}
    for w in found:
        if w.startswith("_Z") or not spell[w].startswith("_Z"):
            parts = nested(spell[w])
            if parts and w not in defined:
                return None, "member %s called as a free function" % spell[w]
            continue
        parts = nested(spell[w])
        if parts and not (declares_member(text, parts[-2], w) or member_only(text, w)):
            return None, "member %s called as a free function" % spell[w]
        if not cxx:
            return None, "C source calls the C++ function %s" % spell[w]
        linked[w] = addrname.ident(spell[w])
    used = {}
    lines = text.split("\n")
    for k, ln in enumerate(lines):
        if TAG.match(ln):
            continue

        def sub(m):
            w = m.group(0)
            if w not in spell or w in defined:
                return w
            if w in linked:
                return linked[w]
            used.setdefault(spell[w], w)
            return spell[w]
        lines[k] = IDENT.sub(sub, ln)
    text = "\n".join(lines)
    for w, new in sorted(linked.items()):
        if w in defined:
            continue
        text = to_cxx(text, new)
        if text is None:
            return None, "%s is declared inside an extern \"C\" block" % new
    add = []
    for newsym, oldw in sorted(used.items()):
        if any(_declares(ln, newsym) for ln in text.split("\n")):
            text = force_extern_c(text, newsym, cxx)
            continue
        if _defines_extern_c(text, newsym):
            continue
        proto = protos.get(plain(oldw) or oldw)
        if proto is None:
            return None, "no prototype for %s" % oldw
        add.append('%s%s %s(%s);' % ('extern "C" ' if cxx else "", proto[0], newsym, proto[1]))
    probe = text + "\n" + "\n".join(add)
    used_t = [t for t in sorted(gone) if re.search(r"\b%s\b" % re.escape(t), probe)]
    bare = [t for t in used_t if not re.search(r"\b(?:struct|class|union)\s+%s\s*[;{:]" % re.escape(t), text)]
    full = [defs[t] for t in bare if t in defs]
    block = ["struct %s;" % t for t in bare if t not in defs] + full + add
    if block:
        text = insert_after_includes(text, block)
    what = ", ".join(["%s->%s" % (o, n) for n, o in sorted(used.items())] +
                     ["%s->%s" % (o, n) for o, n in sorted(linked.items()) if o != n and o not in defined])
    what += "".join(" +def %s" % t for t in used_t if t in defs and defs[t] in full)
    return text, (what.strip() or ("includes" if text != orig else None))


def pool_files(exclude):
    for pool in POOLS:
        for p in sorted(glob.glob("%s/%s/**/*.c*" % (SP, pool), recursive=True)):
            if not p.endswith((".c", ".cpp")) or any(a in p for a in exclude):
                continue
            text = open(p, encoding="utf-8", errors="ignore").read()
            if any(TAG.match(ln) for ln in text.split("\n")) and not any(a in text for a in exclude):
                yield p, text


def locate(path, text):
    tag = next((ln for ln in text.split("\n") if TAG.match(ln)), "") + " " + os.path.basename(path)
    a = re.search(r"(02[0-9a-fA-F]{6})", tag)
    m = re.search(r"ov(\d{3})", tag) or re.search(r"hold_(?:ov)?(\d{3})", path)
    return (m.group(1) if m else "main"), (a.group(1).lower() if a else None)


def gate(mod, addr, path):
    r = subprocess.run([sys.executable, KIT + "/wgate.py", mod, addr, path], capture_output=True, text=True,
                       cwd=REPO, env={**os.environ, "WGATE_ALLOW_COMMITTED": "1"})
    out = (r.stdout + r.stderr).strip().splitlines()
    return next((ln for ln in out if "COMPILE-FAIL" in ln or "NO-COMPILE" in ln), out[-1] if out else "no output")


def store(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def settle(path, text, new, what, apply, check):
    name = os.path.relpath(path, SP)
    target = path if apply else path + ".repool"
    mod, addr = locate(path, text)
    before = gate(mod, addr, path) if apply and addr else ""
    store(target, new)
    if apply and addr:
        after = gate(mod, addr, target)
        if "COMPILE" in after and "COMPILE" not in before:
            store(target, text)
            return ["reverted"], "REVERT %s  rewrite broke the compile: %s" % (name, after[:120])
    counted, verdict = ["rewritten"], ""
    if check:
        mod, addr = locate(path, new)
        verdict = gate(mod, addr, target) if addr else "no address"
        counted.append("NO-COMPILE" if "COMPILE" in verdict else "compiles")
    if not apply:
        os.remove(target)
    return counted, "%s  %s  %s%s" % ("FIX " if apply else "WOULD", name, what,
                                      ("  | " + verdict[:160]) if verdict else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--rev", default="a70058a0")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--exclude", default="")
    a = ap.parse_args()
    ctx = build(a.rev)
    exclude = [x for x in a.exclude.split(",") if x]
    files = ([(p, open(p, encoding="utf-8", errors="ignore").read()) for p in a.paths]
             if a.paths else list(pool_files(exclude)))
    stats, changed = Counter(), []
    for path, text in files:
        new, what = rewrite(text, path.endswith(".cpp"), *ctx)
        if new is None:
            stats["unfixable"] += 1
            print("SKIP  %s  %s" % (os.path.relpath(path, SP), what))
        elif new != text:
            changed.append((path, text, new, what))
    with ThreadPoolExecutor(_kp.workers()) as pool:
        for counted, line in pool.map(lambda job: settle(*job, a.apply, a.check), changed):
            stats.update(counted)
            print(line)
    print("repool: %s" % dict(stats))


if __name__ == "__main__":
    main()
