"""Field menu Items tour: open the menu (X), choose Items, pick the first member, move through the item
list, open the first item's command list, then back out. Screenshots of each step go to
$SP/names/b11/R1/items/f<frame>_<step>.png."""
import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", "items")
START = H.START
tap = H.tap


def play(F):
    F.run(30)
    H.shot(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "A", 90, "items_open")
    tap(F, "A", 90, "items_member")
    tap(F, "Down", 20, "item_down1")
    tap(F, "Down", 20, "item_down2")
    tap(F, "Right", 30, "item_page")
    tap(F, "Left", 30, "item_page_back")
    tap(F, "A", 90, "item_commands")
    tap(F, "Down", 20, "command_down")
    tap(F, "A", 90, "command_pick")
    for i in range(5):
        tap(F, "B", 40, f"back{i}")
