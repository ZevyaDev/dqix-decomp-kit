import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b513_town", os.path.join(os.path.dirname(__file__), "b513_town.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START


def play(F):
    B.play(F)
