import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("battle", os.path.join(os.path.dirname(__file__), "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = {"save": "saves/story/033 - Tyrantula.sav",
         "state": os.path.join(kitpaths.SP, "names", "b8", "R3", "tyb.mst")}
GAME_STATE = 0x020F33D8
LAURA = 0
ROUNDS = 20


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def dead(F):
    stats = u32(F, u32(F, GAME_STATE + 8 + 4 * LAURA) + 0x138)
    return u32(F, stats + 0x14) & 1


def play(F):
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for _ in range(ROUNDS):
        B.wait(F, "menu", lambda: B.round_over(F) or dead(F), 4000)
        if B.finished(F) or dead(F):
            break
        B.choose(F)
        B.choose(F, last=True)
        for _ in range(0, 4000, 4):
            if B.round_over(F) or dead(F):
                break
            F.run(4)
    F.run(240)
