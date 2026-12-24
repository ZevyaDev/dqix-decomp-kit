import importlib.util
import os

spec = importlib.util.spec_from_file_location("b601F_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601F_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
BASE = L.load("b485_wings")
START = BASE.START
GAME_STATE = 0x020F33D8
READS = [("gameState +0x5ccc", GAME_STATE + 0x5CCC, 4)]


def play(F):
    L.play(F, BASE, "colors", READS)
