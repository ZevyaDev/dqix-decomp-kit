import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
ENTRY = int(os.environ.get("B11R1_MISC_ENTRY", "2"))
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", f"miscentry{ENTRY}")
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
    for _ in range(ENTRY):
        tap(F, "Down", 20)
    H.shot(F, "entry_cursor")
    tap(F, "A", 120, "entry_open")
    tap(F, "Down", 30, "entry_down")
    tap(F, "A", 90, "entry_pick")
    tap(F, "Down", 30, "entry_pick_down")
    for i in range(5):
        tap(F, "B", 40, f"back{i}")
