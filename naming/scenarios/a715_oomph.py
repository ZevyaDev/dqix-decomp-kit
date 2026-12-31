"""Natalia casts Oomph on Kheg twice; writes no game memory."""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("a715_buffstages", os.path.join(HERE, "a715_buffstages.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)
START = A.START
A.ROUNDS = [
    [("defend",), ("defend",), ("spell", 3, 3), ("defend",)],
    [("defend",), ("defend",), ("spell", 1, 0), ("defend",)],
]  # a list opens at the entry used last
play = A.play
