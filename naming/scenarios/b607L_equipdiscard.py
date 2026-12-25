import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b607L_equipbag", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b607L_equipbag.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)
B.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b607", "L", "equipdiscard"))
START = B.START


def answer(L):
    for _ in range(5):
        if L.last["ui+3db8"][0] != 5 and L.last["ui+3dd0"][1] == 0:
            return
        L.press("A", 120)


def discard(L, steps):
    L.press("A", 60)
    for _ in range(steps):
        L.press("Down", 20)
    L.press("A", 90)
    answer(L)


def play(F):
    L = B.Logger(F)
    F.run(30)
    for key, wait in (("X", 60), ("Down", 20), ("A", 90), ("A", 300)):
        L.press(key, wait)
    for x, y in ((64, 40), (80, 70), (64, 96), (30, 120), (64, 170)):
        L.tap(x, y, 110)
        if L.last["ui+3db8"][0]:
            L.press("B", 110)
    L.tap(190, 60, 120)
    L.press("Down", 30)
    discard(L, 2)
    L.press("A", 60)
    L.press("Down", 20)
    L.press("A", 60)
    L.tap(178, 124, 30)
    L.press("Right", 30)
    L.press("Right", 60)
    L.press("B", 60)
    L.press("Up", 30)
    if L.last["ui+3db8"][0] == 4:
        L.press("Up", 30)
    discard(L, 1)
    for x, y in ((190, 34), (190, 82)):
        L.press("B", 110)
        L.tap(x, y, 120)
        discard(L, 1)
    for _ in range(4):
        L.press("B", 90)
    L.log.close()
