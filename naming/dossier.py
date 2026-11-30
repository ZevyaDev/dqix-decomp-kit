"""Everything the naming pass knows about one symbol, as compact text for a naming agent.

    python naming/dossier.py <name|addr|type> [--callers N] [--lines N]

Prints the definition, the callees and loaded symbols with their current names and strings, call sites
from up to N callers spread over modules, dynamic observations from $SP/names/dyn, and ledger rows.
For a type (`Struct_x`, `Owner::*`, `Owner::unknown_4_`): every field, plain or named, with up to N of
the functions that use it (fields.py). For a function, DECIDE lists the plain parameters, locals and
used fields that still need a row before `names.py check` passes its batch.
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kitpaths
from graph import Graph
import dyn as dyn_mod
import fields
import names as ledger_mod

CALL_PREFIX = re.compile(r"[=(;,!&|?]|\breturn\b|->|\.\s*$")
TYPE_KEY = re.compile(r"(?:Struct|Enum|Type)_\w+$|\w+::")


def read(repo, rel):
    try:
        with open(f"{repo}/{rel}", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def close(text, i, opener, closer):
    depth = 0
    while i < len(text):
        c = text[i]
        if c == opener:
            depth += 1
        elif c == closer:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def definitions(text, name):
    out = []
    for m in re.finditer(rf"\b{re.escape(name)}\s*\(", text):
        start = text.rfind("\n", 0, m.start()) + 1
        if CALL_PREFIX.search(text[start:m.start()]):
            continue
        end = close(text, m.end() - 1, "(", ")")
        if end < 0:
            continue
        tail = re.match(r"[\s\w]*\{", text[end + 1:])
        if not tail:
            continue
        body_end = close(text, end + 1 + tail.end() - 1, "{", "}")
        if body_end > 0:
            out.append(text[start:body_end + 1])
    return out


def definition(text, name):
    bodies = definitions(text, name)
    return "\n".join(bodies) if bodies else None


def plain_insides(body):
    slots = sorted(set(re.findall(r"\b(?:arg|var)\d+\b", body)), key=lambda s: (s[:3], int(s[3:])))
    members = sorted(set(re.findall(r"(?:->|\.)\s*(unknown\d*_[0-9a-f]+_(?:\d+_)?)", body)))
    return slots, members


def call_site(text, name):
    use = re.compile(rf"\b{re.escape(name)}\b")
    prototype = re.compile(rf'^\s*(?:extern\s+"C"\s+)?(?!return\b)(?:[\w:<>]+[\s*&]+)+{re.escape(name)}\s*\([^;{{]*;')
    for line in text.splitlines():
        if use.search(line) and not prototype.match(line) and not line.lstrip().startswith("extern ") \
                and not definition(line + "{}", name):
            return line.strip()[:160]
    return None


def caller_site(text, caller, name):
    body = definition(text, caller)
    return (call_site(body, name) if body else None) or call_site(text, name)


def label(g, key, moved):
    sym = g.by_key[key]
    return moved.get(sym.name, sym.name)


def dynamic(sym):
    out = []
    for path in sorted(glob.glob(os.path.join(kitpaths.SP, "names", "dyn", "*.json"))):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        hit = data.get("functions", {}).get(f"{sym.module}:{sym.addr:08x}")
        if hit:
            args = "; ".join(" ".join(f"{a:x}" for a in row) for row in hit.get("args", [])[:4])
            out.append(f"{data.get('scenario', os.path.basename(path))}: {hit.get('calls', '?')} call(s)"
                       + (f", r0-r3 {args}" if args else ""))
    return out + dyn_mod.probe_lines(sym)


def site_counts(g, sym):
    out = []
    for region in ("usa", "eur", "jpn"):
        rg = g if region == g.region else Graph(region, g.repo)
        s = sym if rg is g else rg.by_name.get(sym.name)
        if s is None:
            out.append(f"{region} no symbol {sym.name}")
            continue
        sites = rg.sites[s.key]
        out.append(f"{region} {sum(sites.values())} in {len(sites)} functions")
    return "SITES (call instructions in the ROM, per region) " + " | ".join(out)


def dossier(g, sym, n_callers=12, n_lines=160, census=None):
    rows = ledger_mod.rows()
    moved = {r["key"]: r["final"] for r in rows.values() if r["status"] == "landed" and "::" not in r["key"]}
    repo = g.repo
    out = []
    file = g.source_file(sym)
    callers = sorted(g.callers[sym.key] | g.refs[sym.key])
    mods = sorted({m for m, _ in callers})
    out.append(f"{sym.kind.upper()} {sym.name}  {sym.module} 0x{sym.addr:08x} size 0x{sym.size:x}  file {file}  "
               f"reach: {len(g.callers[sym.key])} callers, {len(g.refs[sym.key])} refs, {len(mods)} modules")
    if sym.kind == "func":
        out.append(site_counts(g, sym))
    text = read(repo, file) if file else ""
    if sym.kind == "func":
        body = definition(text, sym.name) or text
        lines = body.splitlines()
        out.append("SOURCE" + (f" (first {n_lines} of {len(lines)} lines)" if len(lines) > n_lines else ""))
        out += lines[:n_lines]
        slots, members = plain_insides(body)
        if slots or members:
            out.append(f"PLAIN INSIDES {' '.join(slots)}" + (f" | members {' '.join(members)}" if members else ""))
        if census is not None:
            info = census.function(sym.name)
            need = [f"{sym.name}::{s}" for s in sorted(info["slots"])]
            need += sorted(f"{t}::{f}" for t, f in info["fields"] if fields.PLAIN.fullmatch(f))
            open_keys = [k for k in need if rows.get(k, {}).get("status") not in ("proposed", "accepted")
                         and not (rows.get(k, {}).get("status") == "landed" and rows[k].get("kind") == "plain")]
            if open_keys:
                out.append(f"DECIDE (a row each, a name or `names.py plain KEY WHY`, or the batch is refused) "
                           f"{' '.join(open_keys)}")
        callees = [label(g, k, moved) for k in sorted(g.callees[sym.key])]
        if callees:
            out.append("CALLS " + " ".join(callees))
    else:
        s = g.string_at(sym)
        if s:
            out.append(f'STRING "{s}"')
        decl = [l.strip() for l in text.splitlines() if re.search(rf"\b{re.escape(sym.name)}\b", l)][:4]
        out += [f"DECL {l}" for l in decl]
    loads = []
    for k in sorted(g.loads[sym.key]):
        t = g.by_key[k]
        s = g.string_at(t) if t.kind == "data" else None
        loads.append(f'{label(g, k, moved)}="{s}"' if s else label(g, k, moved))
    if loads:
        out.append("LOADS " + " ".join(loads))
    picked, seen = [], set()
    for key in sorted(callers, key=lambda k: (k[0] in seen, k)):
        if len(picked) >= n_callers:
            break
        if key[0] in seen and len(seen) < len(mods):
            continue
        seen.add(key[0])
        picked.append(key)
    if picked:
        out.append(f"CALLERS ({len(picked)} of {len(callers)})")
    for key in picked:
        c = g.by_key[key]
        cfile = g.source_file(c)
        site = caller_site(read(repo, cfile), c.name, sym.name) if cfile else None
        out.append(f"  {label(g, key, moved)} [{c.module}] {cfile}: {site or '(asm or not found)'}")
    dyn = dynamic(sym)
    if dyn:
        out.append("DYNAMIC")
        out += [f"  {d}" for d in dyn]
    mine = [r for k, r in rows.items() if k == sym.name or k.startswith(sym.name + "::")]
    if mine:
        out.append("LEDGER")
        out += [f"  {r['status']} {r['key']} -> {r['final']}" for r in mine]
    return "\n".join(out)


def type_dossier(t, n_users=12):
    out = [fields.describe(t, n_users)]
    mine = [r for k, r in ledger_mod.rows().items() if k == t.name or k.startswith(t.name + "::")]
    if mine:
        out.append("LEDGER")
        out += [f"  {r['status']} {r['key']} -> {r['final']}" for r in mine]
    return "\n".join(out)


def main():
    args = sys.argv[1:]
    n_callers = int(args[args.index("--callers") + 1]) if "--callers" in args else 12
    n_lines = int(args[args.index("--lines") + 1]) if "--lines" in args else 160
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or not args[i - 1].startswith("--"))]
    if not names:
        sys.exit(__doc__)
    g = Graph()
    types = fields.census()
    for name in names:
        sym = None if TYPE_KEY.match(name) else g.lookup(name)
        if sym:
            print(dossier(g, sym, n_callers, n_lines, types))
        else:
            t = types.get(fields.owner_of(name))
            print(type_dossier(t, n_callers) if t else f"NOT FOUND {name}")
        print()


if __name__ == "__main__":
    main()
