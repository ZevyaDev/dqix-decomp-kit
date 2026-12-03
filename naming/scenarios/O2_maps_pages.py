import importlib.util
import os

_spec = importlib.util.spec_from_file_location("O2_maps", os.path.join(os.path.dirname(__file__), "O2_maps.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
START = M.START
press = M.press


def play(F):
    F.run(30)
    press(F, "X", 40)
    press(F, "A", 60)
    press(F, "Down", 15)
    press(F, "Down", 15)
    press(F, "A", 300)
    press(F, "Right", 90)
    press(F, "Right", 90)
    press(F, "Left", 90)
    press(F, "A", 200)
    press(F, "A", 300)
    for _ in range(6):
        press(F, "B", 80)
