import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b510_lib2", os.path.join(HERE, "b510_lib2.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
START = L.START
RUN = L.Run("mixed")
PICKS = [(0, ["Left", "Up", "Up"]), (1, ["Left", "Up"]), (2, ["Left"])]


def play(F):
    L.set_tactics(RUN, F, PICKS)
    L.fight(RUN, F, 4)
