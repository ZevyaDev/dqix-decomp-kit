"""Field menu Misc. > Assign Party Tricks: open slot 1's trick list, move Down one trick and confirm it with A,
then B out (the slots are saved). Frames go to $SP/names/b11/R1/trickpick/f<frame>_<step>.png."""
import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", "trickpick")
START = H.START
tap = H.tap


def play(F):
    os.makedirs(H.OUT, exist_ok=True)
    F.run(30)
    H.shot(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "Right", 20)
    tap(F, "Down", 20)
    tap(F, "Down", 20)
    tap(F, "A", 90, "misc_open")
    for _ in range(3):
        tap(F, "Down", 20)
    tap(F, "A", 120, "tricks_open")
    tap(F, "Down", 30, "slot1")
    tap(F, "A", 90, "list_open")
    tap(F, "Down", 30, "list_down")
    tap(F, "A", 90, "list_pick")
    for i in range(5):
        tap(F, "B", 40, f"back{i}")
