import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b503_lib", os.path.join(HERE, "b503_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
START = L.START
RUN = L.Run("equip")
KEYS = (
    ["Down", "Down", "Down", "A", "A", "A", "B", "B"]
    + ["Down", "A", "A", "A", "A", "A"]
    + ["A", "A", "A", "Down", "A", "A"]
)


def play(F):
    L.begin(F)
    RUN.log(F, "menu0")
    RUN.keys(F, KEYS)
    F.run(120)
