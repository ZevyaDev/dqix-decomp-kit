import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b539_browse", os.path.join(os.path.dirname(__file__), "b539_browse.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    F.run(30)
    B.tap(F, "X", 90)
    B.tap(F, "A", 90)
    B.tap(F, "A", 90)
    B.touch(F, 35, 118, 90)
    B.touch(F, 35, 118, 120)
    B.tap(F, "Right", 90)
    B.tap(F, "Down", 40)
    B.tap(F, "Down", 40)
    B.tap(F, "A", 90)
    B.tap(F, "A", 90)
    B.tap(F, "A", 90)
    for _ in range(4):
        B.tap(F, "A", 60)
    F.run(120)
