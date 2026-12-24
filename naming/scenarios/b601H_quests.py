import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b601H_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601H_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

Q = L.load("M3_questcancel")
START = Q.START
ICON_DRAW = 0x021FAED0
WINDOW_ROWS = 0x021152F4 + 0x14C


def icon(con, regs):
    icon_object = regs["r0"]
    number = L.u8(con, icon_object + 6)
    if 0xD2 <= number < 0xE4:
        raw = bytes(con.read(icon_object + 0x3A, 14))
        yield (f"icon {number:#x}", f"+3a {raw[0]} +44 {raw[10] | raw[11] << 8} +46 {raw[12] | raw[13] << 8} "
               f"window +14c {L.u32(con, WINDOW_ROWS)}", f"icon{number:x}")


def play(F):
    L.watch(F, Q.play, "quests", {ICON_DRAW: icon})
