import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


S = load("b13S_status")
F1 = S.F1
START = S.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b469", "status"))
WHO = ((S.KHEG, "kheg"), (S.GARREK, "garrek"), (S.NATALIA, "natalia"), (S.MELANIE, "melanie"), (F1.SLIME, "slime"))


def log(F, tag):
    con = F.cons[0]
    lines = [f"{tag} f{con.frames}"]
    for index, name in WHO:
        st = F1.stats(F, index)
        lines.append(f"  {name} {st:#x} +0x14 {F1.u32(F, st + 0x14):#010x} +0x18 {F1.u32(F, st + 0x18):#010x} "
                     f"+0x22 {F1.u16(F, st + 0x22):#06x} +0x2e {F1.u16(F, st + 0x2e):#06x} "
                     f"+0x3a.. {con.read(st + 0x3a, 3).hex()} +0x5c.. {con.read(st + 0x5c, 35).hex()} "
                     f"+0x7f.. {con.read(st + 0x7f, 35).hex()}")
    with open(os.path.join(OUT, f"set{S.SET}.log"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def play(F):
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, f"set{S.SET}.log"), "w").close()
    S.OUT = OUT
    S.log = log
    S.play(F)
