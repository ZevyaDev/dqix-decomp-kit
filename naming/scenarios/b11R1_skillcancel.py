import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", "skillcancel")
START = H.START
tap = H.tap


def play(F):
    F.run(30)
    H.shot(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "Right", 20)
    tap(F, "Down", 20)
    tap(F, "Down", 20)
    tap(F, "A", 90, "misc_open")
    tap(F, "Down", 20)
    tap(F, "Down", 20)
    tap(F, "A", 120, "whose")
    tap(F, "Down", 30, "whose_down")
    tap(F, "A", 150, "allocate")
    tap(F, "B", 60, "cancel_prompt")
    tap(F, "Up", 30, "cancel_up")
    tap(F, "A", 60, "cancel_yes")
    for i in range(6):
        F.run(60)
        H.shot(F, f"after{i}")
    tap(F, "B", 60, "back")
