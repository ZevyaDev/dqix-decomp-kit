import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b601I_gesture", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601I_gesture.py"))
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)
L = G.L

START = G.START
PARTY = L.GAME_STATE + 0x2A04


def folder(name):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b615", "E", name))
    os.makedirs(out, exist_ok=True)
    return out


L.folder = folder


def sample(con):
    yield from G.sample(con)
    obj = L.game_object(con, 0)
    if obj:
        low = con.read(obj + 0xC1, 1)[0] & 3
        yield "c1", low, f"+c1 & 3 = {low}", None
    slots = list(bytes(con.read(PARTY + 0x2C8D, 7)))
    yield "slots", slots, f"party +2c8d {slots}", None


def tap(F, key, wait, name):
    F.hold(0, [key], 3)
    F.run(wait)
    L.save_png(F.cons[0], os.path.join(folder.out, f"s{F.cons[0].frames:05d}_{name}.png"))


def actions(F):
    F.run(30)
    tap(F, "X", 60, "menu")
    for key, wait, name in (("Right", 20, "right"), ("Down", 20, "down1"), ("Down", 20, "down2"), ("A", 90, "misc")):
        tap(F, key, wait, name)
    for i in range(3):
        tap(F, "Down", 20, f"misc_down{i}")
    tap(F, "A", 120, "tricks")
    for i in range(3):
        tap(F, "Down", 30, f"slot{i + 1}")
    tap(F, "A", 90, "list3")
    tap(F, "A", 90, "picked3")
    tap(F, "Down", 30, "slot4")
    tap(F, "A", 90, "list4")
    tap(F, "Down", 30, "list4_down")
    tap(F, "A", 90, "picked4")
    for i in range(3):
        tap(F, "Down", 30, f"to_confirm{i}")
    tap(F, "A", 120, "confirm")
    for i in range(3):
        tap(F, "B", 60, f"back{i}")
    F.run(60)
    G.gesture(F, "Down", 600)
    F.run(120)


def play(F):
    folder.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b615", "E", "trickslots"))
    os.makedirs(folder.out, exist_ok=True)
    L.watch(F, actions, sample, "gesturequeue")
