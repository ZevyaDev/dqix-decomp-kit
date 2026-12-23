import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b505_recruit", os.path.join(os.path.dirname(__file__), "b505_recruit.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START


def play(F):
    B.play(F)
