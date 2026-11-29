"""Field menu Misc. > Tactics, then Garrek's row: open his tactic list (first column), look, back; move to the
colour column (third), open the colour choice, look, back; then back out. Frames go to
$SP/names/b11/R1/tactics/f<frame>_<step>.png."""
import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", "tactics")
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
    tap(F, "A", 90, "tactics_open")
    tap(F, "Down", 20, "garrek_row")
    tap(F, "A", 90, "tactic_list")
    tap(F, "Down", 20, "tactic_down")
    tap(F, "B", 60, "tactic_back")
    tap(F, "Right", 20)
    tap(F, "Right", 20, "colour_cursor")
    tap(F, "A", 90, "colour_open")
    tap(F, "Right", 20, "colour_right")
    tap(F, "B", 60, "colour_back")
    for i in range(4):
        tap(F, "B", 40, f"back{i}")
