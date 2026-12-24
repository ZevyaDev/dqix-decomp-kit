"""Struct fields and the functions that use them: which types still carry plain fields, and how far they reach.

    python naming/fields.py [--region usa] TYPE...    every field of TYPE, plain or named, and the functions using it

TYPE is a type name, `Owner::*` or a member key `Owner::unknown_4_`. A type's users are the functions that read
or write its fields. rank.py ranks types with plain fields by their users, beside functions and globals;
names.py check needs a row for each plain parameter, local and used field of a batch's functions. The
census is cached per decomp HEAD in $SP/names/census/<region>.json while src, include and config are clean.
"""
import collections
import contextlib
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kitpaths
import namerules
import plainnames

PLAIN = re.compile(r"unknown\d*_[0-9a-f]+_(?:\d+_)?")
SOURCES = (".c", ".cpp", ".h", ".hpp", ".inc", "symbols.txt")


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


class Census(dict):
    def __init__(self, types=(), functions=None):
        super().__init__(types)
        self.functions = functions if functions is not None else {}

    def function(self, name):
        return self.functions.get(name, {"fields": set(), "slots": set()})


def own_name(qualified):
    return qualified.rpartition("::")[2]


def scan(tree, region):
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
    out = Census()

    def function(fn):
        f = decls.get(fn)
        if not f or f["k"] != "D":
            return None, None
        return f, out.functions.setdefault(own_name(f["q"]), {"fields": set(), "slots": set()})

    for d in decls.values():
        if d["k"] == "F" and d["n"]:
            name = type_name(d["owner"])
            if name:
                out.setdefault(name, Type(name)).fields.setdefault(d["n"], d["off"])
        elif d["k"] in ("P", "V") and d["n"] and namerules.SLOT.fullmatch(d["n"]):
            for fn in d.get("fns", [d["fn"]]):
                info = function(fn)[1]
                if info is not None:
                    info["slots"].add(d["n"])
    for fn, used in model.uses.items():
        f, info = function(fn)
        if f is None:
            continue
        where = module_of(addrs.get(f.get("m")) or addrs.get(f["q"]) or plainnames.addr_from(f["q"]))
        for target in used:
            d = decls.get(target)
            if not d or d["k"] != "F" or not d["n"]:
                continue
            t = out.get(type_name(d["owner"]))
            if t is not None:
                t.users[f["q"]] = where
                t.field_users[d["n"]].add(f["q"])
                info["fields"].add((t.name, d["n"]))
    return out


def head_of(tree):
    import subprocess
    git = ["git", "-C", tree]
    head = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True)
    dirty = subprocess.run(git + ["status", "--porcelain", "--", "src", "include", "config"],
                           capture_output=True, text=True)
    changed = [line for line in dirty.stdout.splitlines() if line.rstrip().endswith(SOURCES)]
    if head.returncode or dirty.returncode or changed:
        return None
    return head.stdout.strip()


def dump(c, head):
    return {"head": head,
            "types": {n: {"fields": t.fields, "users": t.users,
                          "field_users": {f: sorted(u) for f, u in t.field_users.items()}} for n, t in c.items()},
            "functions": {n: {"fields": sorted(i["fields"]), "slots": sorted(i["slots"])}
                          for n, i in c.functions.items()}}


def load(data):
    c = Census()
    for n, d in data["types"].items():
        t = c[n] = Type(n)
        t.fields, t.users = d["fields"], d["users"]
        t.field_users.update({f: set(u) for f, u in d["field_users"].items()})
    c.functions = {n: {"fields": {tuple(f) for f in i["fields"]}, "slots": set(i["slots"])}
                   for n, i in data["functions"].items()}
    return c


def same_path(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def cache_path(tree, region):
    import zlib
    own = "" if same_path(tree, kitpaths.REPO) else \
        f"-{zlib.crc32(os.path.normcase(os.path.abspath(tree)).encode()):08x}"
    return os.path.join(kitpaths.SP, "names", "census", f"{region}{own}.json")


def lock_file(fh):
    if os.name == "nt":
        import msvcrt
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextlib.contextmanager
def scanning(path):
    with open(path + ".scan", "a+b") as fh:
        while True:
            try:
                lock_file(fh)
                break
            except OSError:
                time.sleep(0.5)
        yield


def census(tree=None, region="usa"):
    import json
    tree = tree or kitpaths.REPO
    head = head_of(tree)
    if not head:
        return scan(tree, region)
    path = cache_path(tree, region)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with scanning(path):
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if data.get("head") == head and same_path(data.get("tree", ""), tree):
                return load(data)
        c = scan(tree, region)
        with open(path + ".new", "w", encoding="utf-8") as fh:
            json.dump(dict(dump(c, head), tree=tree), fh)
        os.replace(path + ".new", path)
    return c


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
