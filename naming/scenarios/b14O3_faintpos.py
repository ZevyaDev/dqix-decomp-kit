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


FAINT = load("faint")
START = FAINT.START
GAME_STATE = 0x020F33D8
COMBATANTS = (0, 1, 2, 3, 0xC0)
LOG = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "O3", "faintpos.log"))


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def snapshot(F):
    parts = []
    for index in COMBATANTS:
        obj = u32(F, GAME_STATE + 8 + 4 * index)
        if not 0x02000000 <= obj < 0x02400000:
            continue
        x, _, z = struct.unpack("<3i", F.cons[0].read(obj + 0x44, 12))
        state = u32(F, obj + 0x13C)
        if not 0x02000000 <= state < 0x02400000:
            parts.append(f"{index:#x} pos {x},{z}")
            continue
        cells = F.cons[0].read(state + 0x1C, 3)
        parts.append(f"{index:#x} pos {x},{z} cells {cells[0]:#x}/{cells[1]:#x}/{cells[2]:#x} "
                     f"+0x20 {u32(F, state + 0x20):#x}")
    return " | ".join(parts)


def play(F):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    out = open(LOG, "w", encoding="utf-8", newline="\n")
    run = F.run
    last = [None]

    def watched(frames):
        result = run(frames)
        line = snapshot(F)
        if line != last[0]:
            last[0] = line
            out.write(f"f{F.cons[0].frames} {line}\n")
        return result

    F.run = watched
    try:
        FAINT.play(F)
    finally:
        F.run = run
        out.close()
