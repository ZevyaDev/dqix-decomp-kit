import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L = load("b501_lib")
O = load("O1_forced")
START = L.START
EXAMINE_WINDOW = 10
RAGE = 0x1000
BUFF_SHIFT = {"attack": 0, "defense": 3, "agility": 6, "charm": 9, "might": 12, "mending": 15, "spellres": 18,
              "breathres": 21, "evasion": 27}
BUFF_FLAG = {"attack": 0x400, "defense": 0x800, "agility": 0x1000, "charm": 0x2000, "might": 0x4000,
             "mending": 0x8000, "spellres": 0x10000, "breathres": 0x20000, "evasion": 0x2000000}
CASES = [("none", {}), ("rage", {"timed": RAGE, "target": 0}), ("rage_again", {"timed": RAGE, "target": 2})]
CASES += [(f"tension{n}", {"tension": n}) for n in (1, 2, 3, 4)]
CASES += [(f"{buff}{n}", {"buff": (buff, n)}) for buff in ("attack", "defense", "agility", "spellres")
          for n in (2, 1, -1, -2)]
CASES += [(f"{buff}{n}", {"buff": (buff, n)}) for buff in ("might", "mending", "charm", "breathres", "evasion")
          for n in (1, 2)]
CASES += [(f"flag{flag:x}", {"status": flag}) for flag in (0x200, 0x10000000, 0x200000, 8, 0x10, 0x20, 0x100)]
CASES += [(f"cause{n}", {"status": 0x80000, "word22": n << 2}) for n in (2, 5, 3, 4, 6, 7, 8)]
CASES += [(f"dazzle{n}", {"status": 0x40, "word22": n << 6}) for n in (1, 2, 3, 4)]
CASES += [(f"poison{n}", {"status": 2, "word22": n}) for n in (1, 2)]
CASES += [("poison1_and_asleep", {"status": 0x12, "word22": 1})]


class Run(L.Run):
    def __init__(self, name):
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b617", "Q", name))

    def write(self, line):
        with open(os.path.join(self.out, "run.log"), "a") as fh:
            fh.write(line + "\n")

    def top(self, F):
        stack = bytes(F.cons[0].read(L.STACK, 9))
        return stack[stack[8]]


RUN = Run("status")


def fields(F, stats):
    raw = bytes(F.cons[0].read(stats, 0x5C))
    status, timed = struct.unpack_from("<II", raw, 0x14)
    word22 = struct.unpack_from("<H", raw, 0x22)[0]
    buffs = struct.unpack_from("<I", raw, 0x58)[0]
    return (f"+0x14 {status:#x} +0x18 {timed:#x} +0x22 {word22:#x} +0x24 {raw[0x24]} "
            f"+0x2e {struct.unpack_from('<h', raw, 0x2E)[0]} +0x58 {buffs:#x}")


def force(F, stats, case):
    con = F.cons[0]
    status = case.get("status", 0)
    buffs = 0
    if "buff" in case:
        buff, stage = case["buff"]
        status = BUFF_FLAG[buff]
        buffs = (stage & 7) << BUFF_SHIFT[buff]
    con.write(stats + 0x14, struct.pack("<II", status, case.get("timed", 0)))
    con.write(stats + 0x22, struct.pack("<HB", case.get("word22", 0), case.get("tension", 0)))
    con.write(stats + 0x2E, struct.pack("<h", case.get("target", -1)))
    con.write(stats + 0x58, struct.pack("<I", buffs))


def play(F):
    L.begin(F)
    RUN.log(F, "menu0")
    stats = O.stats(F, O.SLIME)
    RUN.write(f"  enemy {O.SLIME:#x} current stats {stats:#x}: {fields(F, stats)}")
    L.B.press(F, "Down")
    F.run(20)
    for name, case in CASES:
        force(F, stats, case)
        start = F.cons[0].frames
        L.B.press(F, "A")
        F.run(110)
        RUN.write(f"f{start} FORCED {name}: {fields(F, stats)} window {RUN.top(F)}")
        RUN.shot(F, name)
        for _ in range(8):
            if RUN.top(F) != EXAMINE_WINDOW:
                break
            L.B.press(F, "A")
            F.run(24)
        if RUN.top(F) == EXAMINE_WINDOW:
            RUN.write(f"f{F.cons[0].frames} {name}: the window is still open")
            return
