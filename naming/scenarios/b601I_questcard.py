import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("b601I_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601I_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

QUESTS = L.load("quests")
START = QUESTS.START
QUEST_DISPLAY = 0x02398DD8


def sample(con):
    b = bytes(con.read(QUEST_DISPLAY, 0xE0))
    allocators, metatiles = struct.unpack_from("<I", b, 0)[0], struct.unpack_from("<I", b, 0xB4)[0]
    if not (L.in_ram(allocators) and L.in_ram(metatiles)):
        return
    sprite_metatiles = struct.unpack_from("<I", b, 0xA0)[0]
    task = struct.unpack_from("<i", b, 0xBC)[0]
    number, flags = struct.unpack_from("<h", b, 0xD2)[0], struct.unpack_from("<H", b, 0xDA)[0]
    value = (number, b[0xD4], b[0xD5], b[0xD6], flags)
    text = (f"number {number} +d4 {b[0xD4]} +d5 {b[0xD5]} +d6 {b[0xD6]} flags {flags:#x} task {task} "
            f"+a0 {sprite_metatiles:#x} +ac {struct.unpack_from('<H', b, 0xAC)[0]} +b0 {b[0xB0]} +b4 {metatiles:#x} "
            f"+3d saved {b[0x3D]} +5c {b[0x5C]:#x}")
    yield "card", value, text, f"state{b[0xD4]}_step{b[0xD5]}_number{number}"


def play(F):
    L.watch(F, QUESTS.play, sample, "questcard")
