"""Field menu Attributes, then its last entry (Whole Party): X, Down Down, A, Down x4, A, look through it with Down/Right, back out. Frames go to $SP/names/b11/R1/wholeparty/f<frame>_<step>.png."""
import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", "wholeparty")
START = H.START
tap = H.tap


def play(F):
    F.run(30)
    H.shot(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "Down", 20)
    tap(F, "Down", 20)
    tap(F, "A", 90, "attributes_open")
    for i in range(4):
        tap(F, "Down", 20)
    H.shot(F, "wholeparty_cursor")
    tap(F, "A", 120, "wholeparty_open")
    tap(F, "Down", 30, "wholeparty_down")
    tap(F, "Right", 30, "wholeparty_right")
    tap(F, "A", 90, "wholeparty_pick")
    for i in range(4):
        tap(F, "B", 40, f"back{i}")
