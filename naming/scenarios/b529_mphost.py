import importlib.util
import os

_spec = importlib.util.spec_from_file_location("A_mphost", os.path.join(os.path.dirname(__file__), "A_mphost.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START


def play(F):
    B.play(F)
