"""Struct fields and the functions that use them: which types still carry plain fields, and how far they reach.

    python naming/fields.py [--region usa] TYPE...    every field of TYPE, plain or named, and the functions using it

TYPE is a type name, `Owner::*` or a member key `Owner::unknown_4_`. A type's users are the functions that read
or write its fields. rank.py ranks types with plain fields by their users, beside functions and globals.
"""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kitpaths
import plainnames

PLAIN = re.compile(r"unknown\d*_[0-9a-f]+_(?:\d+_)?")


class Type:
    def __init__(self, name):
        self.name = name
        self.fields = {}
        self.users = {}
        self.field_users = collections.defaultdict(set)

    def ordered(self):
        return sorted(self.fields, key=lambda f: (self.fields[f] if self.fields[f] is not None else -1, f))

    def plain(self):
        return [f for f in self.ordered() if PLAIN.fullmatch(f)]

    def modules(self, users=None):
        return collections.Counter((self.users if users is None else users).values())

    def plain_users(self):
        return {u: self.users[u] for f in self.plain() for u in self.field_users.get(f, ())}


def module_of(addr):
    return "?" if not addr else "main" if addr[0] == 0 else f"ov{addr[0] - 1:03d}"


def census(tree=None, region="usa"):
    tree = tree or kitpaths.REPO
    model = plainnames.scan_tree(tree, plainnames.sources(tree), [region])
    decls = model.decls
    aliases = {}
    for d in decls.values():
        if d["k"] == "T" and d.get("under"):
            aliases.setdefault(d["under"], d["n"])

    def type_name(rec):
        d = decls.get(rec)
        return (d["n"] if d and d.get("n") else None) or aliases.get(rec)

    addrs, _ = plainnames.symbol_tables(tree)
    types = {}
    for d in decls.values():
        if d["k"] == "F" and d["n"]:
            name = type_name(d["owner"])
            if name:
                types.setdefault(name, Type(name)).fields.setdefault(d["n"], d["off"])
    for fn, used in model.uses.items():
        f = decls.get(fn)
        if not f or f["k"] != "D":
            continue
        where = module_of(addrs.get(f.get("m")) or addrs.get(f["q"]) or plainnames.addr_from(f["q"]))
        for target in used:
            d = decls.get(target)
            if not d or d["k"] != "F" or not d["n"]:
                continue
            t = types.get(type_name(d["owner"]))
            if t is not None:
                t.users[f["q"]] = where
                t.field_users[d["n"]].add(f["q"])
    return types


def owner_of(key):
    return key.partition("::")[0]


def describe(t, n_users=8):
    mods = t.modules()
    out = [f"TYPE {t.name}  fields {len(t.fields)}, plain {len(t.plain())}  "
           f"users {len(t.users)} in {len(mods)} modules ({', '.join(f'{m} {c}' for m, c in mods.most_common(4))})"]
    for f in t.ordered():
        off = t.fields[f]
        users = sorted(t.field_users.get(f, ()))
        where = f"0x{off // 8:x}" if off is not None and off >= 0 else "?"
        shown = " ".join(f"{u} [{t.users[u]}]" for u in users[:n_users])
        more = f" +{len(users) - n_users}" if len(users) > n_users else ""
        out.append(f"  {where:>6} {f:28} {'PLAIN' if PLAIN.fullmatch(f) else 'named'}  "
                   f"users {len(users)}{': ' + shown + more if users else ''}")
    return "\n".join(out)


def main():
    args = sys.argv[1:]
    region = args[args.index("--region") + 1] if "--region" in args else "usa"
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--region")]
    if not names:
        sys.exit(__doc__)
    types = census(region=region)
    for name in names:
        t = types.get(owner_of(name))
        print(describe(t) if t else f"NOT FOUND {name}")


if __name__ == "__main__":
    main()
