"""Field menu, the left column's third entry (Attributes): open the menu (X), Down Down, open it, move to the
second member and pick them (the attributes screen opens), then back out. Frames go to
$SP/names/b11/R1/menurow3/f<frame>_<step>.png."""
import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", "menurow3")
START = H.START
tap = H.tap


def play(F):
    F.run(30)
    H.shot(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "Down", 20)
    tap(F, "Down", 20, "left3_cursor")
    tap(F, "A", 90, "left3_open")
    tap(F, "Down", 20, "left3_down")
    tap(F, "A", 90, "left3_pick")
    for i in range(3):
        tap(F, "B", 40, f"left3_back{i}")
