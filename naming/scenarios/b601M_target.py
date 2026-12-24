import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b601M_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601M_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
WINDOW_REBUILD = 0x0215B9A4
START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
KEYS = ([("X", 60), ("A", 120), ("A", 180)] + [("Down", 30)] * 5 + [("A", 240), ("A", 120)] + [("Right", 40)] * 9
        + [("A", 90), ("A", 120), ("Down", 40), ("Down", 40), ("Up", 40), ("Up", 40)] + [("A", 120)] + [("A", 90)] * 4)


def play_keys(F):
    F.run(30)
    for key, wait in KEYS:
        F.hold(0, [key], 3)
        F.run(wait)


def fields(con):
    yield from L.menu_fields(con)
    canvas = L.H.u32(con, L.MENU)
    window = L.H.u32(con, canvas + 0x10) if L.H.in_ram(canvas) else 0
    layout = L.H.u32(con, window + 4) if L.H.in_ram(window) else 0
    if L.H.in_ram(layout):
        yield "message layout +3f bit 0", L.H.u8(con, layout + 0x3F) & 1, "layout"


def rebuild(con, regs):
    if regs["r0"] == L.MENU:
        yield "menu +1bcc at the window rebuild", L.H.u32(con, L.MENU + 0x1BCC), "linked"


class Base:
    play = staticmethod(play_keys)


def play(F):
    L.watch(F, Base, "target", {L.LINKED_REDRAW: L.redraw, WINDOW_REBUILD: rebuild}, fields)
