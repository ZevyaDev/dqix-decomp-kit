import importlib.util
import os

import kitpaths

os.environ.setdefault("B473_CASE", "icepit")
_spec = importlib.util.spec_from_file_location("b473_zoma", os.path.join(os.path.dirname(__file__), "b473_zoma.py"))
Z = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(Z)

START = Z.START


def play(F):
    L = Z.Logger(F, "icepit")
    F.run(30)
    Z.tap(F, L, "X", 60)
    Z.tap(F, L, "A", 120)
    Z.tap(F, L, "Down", 30)
    Z.tap(F, L, "Down", 30)
    Z.tap(F, L, "A", 200, "maps")
    for n in range(3):
        Z.tap(F, L, "Right", 60)
    for n in range(5):
        Z.tap(F, L, "Down", 20)
    L.shot("icepit_row")
    Z.tap(F, L, "A", 90, "map_choice")
    Z.tap(F, L, "A", 120, "sets_out")
    for n in range(6):
        Z.tap(F, L, "B", 60)
    L.shot("field")
    Z.enter(F, L, 40001, 41100)
