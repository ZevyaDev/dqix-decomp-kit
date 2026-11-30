import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("battle", os.path.join(os.path.dirname(__file__), "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
GAME_STATE = 0x020F33D8
COMBATANTS = (0, 1, 2, 3, 0xC0)
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M2", "cells")) + ".log"


def u32(con, addr):
    return struct.unpack("<I", con.read(addr, 4))[0]


def cells(con):
    out = []
    for i in COMBATANTS:
        obj = u32(con, GAME_STATE + 8 + 4 * i)
        rec = u32(con, obj + 0x13C) if 0x02000000 <= obj < 0x02400000 else 0
        if 0x02000000 <= rec < 0x02400000:
            out.append((i, obj, tuple(con.read(rec + 0x1C, 3))))
    return tuple(out)


def play(F):
    con = F.cons[0]
    lines = []
    last = [None]
    run = F.run

    def logged(frames):
        result = run(frames)
        now = cells(con)
        if now != last[0]:
            lines.append(f"f{con.frames} " + " ".join(
                f"{i:#x}@{obj:#x}:cell={c[0]:#x},next={c[1]:#x},reserved={c[2]:#x}" for i, obj, c in now))
            last[0] = now
        return result

    F.run = logged
    try:
        B.play(F)
    finally:
        F.run = run
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
