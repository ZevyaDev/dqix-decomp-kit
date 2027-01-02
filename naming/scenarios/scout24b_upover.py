import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scout24b_lib", os.path.join(os.path.dirname(__file__), "scout24b_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
START = L.B.START


def play(F):
    L.zoom(F, 2, 2)
    L.prowl(F, "upover")
