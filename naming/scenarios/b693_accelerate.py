import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b501_lib", os.path.join(HERE, "b501_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
START = L.START


def play(F):
    L.begin(F)
    for key in ["A"] + ["Down", "Down", "A"] * 2 + ["Down", "A", "Right", "A", "A", "A"]:
        L.B.press(F, key)
        F.run(40)
    F.run(1500)
