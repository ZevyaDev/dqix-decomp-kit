import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b601H_maps", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601H_maps.py"))
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)

A = G.L.load("b8M5_accolades")
START = A.START


def play(F):
    G.L.watch(F, A.play, "accolades", {G.GRID_INPUT: G.grid})
