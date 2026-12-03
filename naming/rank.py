"""Rank plain names by reach: functions by the functions that call them, reference them or that they call,
globals by the functions that reference them, types by the functions that use their plain fields.

    python naming/rank.py [--region usa] [--top N]     writes $SP/names/rank.tsv, prints the top N

Columns: key, kind (func|data|type), module, addr, size, callers (distinct functions that call it),
modules (distinct modules those callers live in), refs (distinct functions that load its address),
callees (distinct functions it calls), score = callers + callees + refs + 4 * (modules - 1).
A type's key is `Owner::*`, its size the number of plain fields,
its callers the functions that read or write those fields, and its module where most of them live;
`reservations.py take Owner::*` holds every field. Named and upstream symbols are left out, and so are keys
someone else holds in an open kit issue or decomp pull request (`reservations.py`).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kitpaths
import namerules
import reservations
import fields
from graph import Graph, Symbol


def rank(g, types=()):
    rows = []
    for key, sym in g.by_key.items():
        if not namerules.DEFAULT.fullmatch(sym.name):
            continue
        users = g.callers[key] | g.refs[key]
        e = len(g.callees[key])
        if not users and not e:
            continue
        mods = {m for m, _ in users} or {sym.module}
        c, r = len(g.callers[key]), len(g.refs[key])
        rows.append((c + e + r + 4 * (len(mods) - 1), sym, c, len(mods), r, e))
    for t in types:
        users = t.plain_users()
        if not users:
            continue
        mods = t.modules(users)
        addr = namerules.address_of(t.name) or ""
        sym = Symbol(f"{t.name}::*", "type", mods.most_common(1)[0][0], int(addr[-8:], 16) if addr else 0,
                     len(t.plain()))
        rows.append((len(users) + 4 * (len(mods) - 1), sym, len(users), len(mods), 0, 0))
    rows.sort(key=lambda x: (-x[0], x[1].name))
    return rows


def main():
    args = sys.argv[1:]
    region = args[args.index("--region") + 1] if "--region" in args else "usa"
    top = int(args[args.index("--top") + 1]) if "--top" in args else 30
    rows = rank(Graph(region), fields.census(region=region).values())
    try:
        held = reservations.taken_by_others([row[1].name for row in rows])
    except (RuntimeError, OSError) as e:
        held = {}
        print(f"WARN reservations not checked ({e}): look at the open kit issues yourself")
    rows = [row for row in rows if row[1].name not in held]
    out = os.path.join(kitpaths.SP, "names", "rank.tsv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("key\tkind\tmodule\taddr\tsize\tcallers\tmodules\trefs\tcallees\tscore\n")
        for score, s, c, mm, r, e in rows:
            fh.write(f"{s.name}\t{s.kind}\t{s.module}\t{s.addr:08x}\t{s.size}\t{c}\t{mm}\t{r}\t{e}\t{score}\n")
    for score, s, c, mm, r, e in rows[:top]:
        size = f"plain={s.size:<4}" if s.kind == "type" else f"size={s.size:<5}"
        print(f"{score:5} {s.name:28} {s.kind:4} {s.module:5} {size} callers={c:<4} callees={e:<4} "
              f"modules={mm:<3} refs={r}")
    kinds = {k: sum(1 for row in rows if row[1].kind == k) for k in ("func", "data", "type")}
    print(f"{len(rows)} ranked ({', '.join(f'{n} {k}' for k, n in kinds.items())}) -> {out}"
          + (f"; {len(held)} held by others left out" if held else ""))


if __name__ == "__main__":
    main()
