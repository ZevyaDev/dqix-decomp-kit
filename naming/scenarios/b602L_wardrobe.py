import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b602L_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b602L_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def press(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def browse(F):
    F.run(30)
    press(F, "X", 60)
    press(F, "Right", 20)
    press(F, "Down", 20)
    press(F, "A", 200)
    press(F, "Down", 30)
    press(F, "A", 200)
    for _ in range(2):
        press(F, "Down", 30)
    press(F, "A", 150)
    press(F, "A", 90)
    for _ in range(12):
        for _ in range(4):
            press(F, "Down", 25)
        press(F, "Right", 40)


def play(F):
    L.watch(F, browse, "wardrobe")
