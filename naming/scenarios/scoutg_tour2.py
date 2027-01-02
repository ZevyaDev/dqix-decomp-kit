import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scoutg_tourlib", os.path.join(os.path.dirname(__file__), "scoutg_tourlib.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
START = M.START


def play(F):
    M.tour(F, 2, range(5, 3, -1))
