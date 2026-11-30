import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("battle", os.path.join(os.path.dirname(__file__), "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
GAME_STATE = 0x020F33D8
NATALIA, GARREK = 2, 3


def u16(F, addr):
    return struct.unpack("<H", F.cons[0].read(addr, 2))[0]


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def stats(F, index):
    return u32(F, u32(F, GAME_STATE + 8 + 4 * index) + 0x138)


def set_hp(F, index, hp):
    F.cons[0].write(stats(F, index), struct.pack("<H", hp))


def play(F):
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    set_hp(F, GARREK, 1)
    set_hp(F, NATALIA, u16(F, stats(F, NATALIA) + 4) // 5)
    F.run(30)
    B.choose(F)
    B.choose(F, ("Right", 1), ("Down", 1))
    B.choose(F, ("page", 0), ("Down", 2))
    F.run(120)
