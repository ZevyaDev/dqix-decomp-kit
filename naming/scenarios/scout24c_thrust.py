import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scout24c_lib", os.path.join(os.path.dirname(__file__), "scout24c_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
G = L.load("grotto")
START = G.START


def play(F):
    G.play(F)
    cursor = {}
    L.round_of(F, [L.abil(10, 0), L.abil(6, 2), None, L.abil(0, 3)], cursor)
    L.menu(F)
