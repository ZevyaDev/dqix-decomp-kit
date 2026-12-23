import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b501_lib", os.path.join(HERE, "b501_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
START = L.START
RUN = L.Run("fight")
KHEG = ["A", "Down", "A", "A", "B", "B"]
LISTS = ["Right", "A", "B", "Up", "A", "B", "Left", "Down", "Down", "A"]
MEMBER = ["Down", "A", "B"] + LISTS
FIRST = KHEG + LISTS


def play(F):
    L.begin(F)
    RUN.log(F, "menu0")
    RUN.keys(F, FIRST)
    for _ in range(3):
        RUN.keys(F, MEMBER)
    F.run(300)
    RUN.log(F, "end")
