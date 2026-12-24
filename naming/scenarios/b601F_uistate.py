import importlib.util
import os

spec = importlib.util.spec_from_file_location("b601F_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601F_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
BASE = L.load("battle")
START = BASE.START
SCENE = 0x02391A50
UI = SCENE + 0x3760
READS = [(f"ui +{off:#x}", UI + off, size) for off, size in
         ((0x21C, 1), (0x21D, 1), (0x1D70, 1), (0x1D81, 1), (0x940, 4), (0x944, 4))]


def play(F):
    L.play(F, BASE, "uistate", READS, lambda con: con.read(BASE.BATTLE, 1)[0] != 0)
