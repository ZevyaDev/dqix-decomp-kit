"""Field menu, the right column's third entry (Misc.): X, Right, Down Down, A, Down, A, back out. Frames go to $SP/names/b11/R1/misc/f<frame>_<step>.png."""
import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", "misc")
START = H.START
tap = H.tap


def play(F):
    F.run(30)
    H.shot(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "Right", 20)
    tap(F, "Down", 20)
    tap(F, "Down", 20, "misc_cursor")
    tap(F, "A", 90, "misc_open")
    tap(F, "Down", 20, "misc_down")
    tap(F, "A", 90, "misc_pick")
    tap(F, "Down", 20, "misc_pick_down")
    for i in range(4):
        tap(F, "B", 40, f"back{i}")
