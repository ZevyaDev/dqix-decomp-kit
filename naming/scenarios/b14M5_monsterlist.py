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


B = load("battle")
START = B.START
GAME_STATE = 0x020F33D8
TABLE = GAME_STATE + 0x75F0
ENTRIES = 0x134
LOG = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M5", "monsterlist.log"))


def table(con):
    return struct.unpack(f"<{ENTRIES}I", con.read(TABLE, 4 * ENTRIES))


def fields(word):
    return f"{word:#010x} count={word & 0x3FF} bit10={(word >> 10) & 1} drop1={(word >> 11) & 0x7F} drop2={(word >> 18) & 0x7F}"


def play(F):
    con = F.cons[0]
    out = []
    before = table(con)
    out.append(f"f{con.frames} start: {sum(1 for w in before if w & 0x3FF)} of {ENTRIES} entries with a nonzero count")
    try:
        B.play(F)
    finally:
        after = table(con)
        out.append(f"f{con.frames} end: {sum(1 for w in after if w & 0x3FF)} of {ENTRIES} entries with a nonzero count")
        for i, (a, b) in enumerate(zip(before, after)):
            if a != b:
                out.append(f"  id {i + 1} (entry {i}, {TABLE + 4 * i:#x}): {fields(a)} -> {fields(b)}")
        with open(LOG, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(out) + "\n")
