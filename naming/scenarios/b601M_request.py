import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b601M_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601M_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
BASE = L.load("b536_guest_transfer")
START = BASE.START


def play(F):
    L.watch(F, BASE, "request", L.MENU_POINTS, L.menu_fields)
