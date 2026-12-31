import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("a715_buffstages", os.path.join(HERE, "a715_buffstages.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)
START = A.START
A.ROUNDS = [
    [("ability", 9, 1), ("defend",), ("spell", 2, 0), ("spell", 1, 3)],
    [("ability", 1, 0), ("defend",), ("spell", 1, 0), ("spell", 1, 0)],
]
play = A.play
