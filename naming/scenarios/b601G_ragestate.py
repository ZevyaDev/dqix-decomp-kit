import importlib.util
import os

spec = importlib.util.spec_from_file_location("b601G_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601G_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
BASE = L.load("b8R3_tyrantula")
START = BASE.START
ENEMY = 0x02397874
READS = [(f"enemy +{off:#x}", ENEMY + off, 1) for off in (0x17F, 0x180, 0x181, 0x182)]


def play(F):
    L.play(F, BASE, "ragestate", READS, lambda con: con.read(BASE.B.BATTLE, 1)[0] != 0)
