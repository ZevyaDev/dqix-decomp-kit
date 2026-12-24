import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b602L_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b602L_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
BASE = L.load("C5_krakpot")
START = BASE.START


def play(F):
    L.watch(F, BASE.play, "krak")
