import importlib.util
import os

spec = importlib.util.spec_from_file_location("b601F_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601F_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
BASE = L.load("battle")
START = BASE.START
SCENE = 0x02391A50
UI = SCENE + 0x3760
PANELS = [UI + 0x958 + i * 0x448 for i in range(4)]
READS = [(f"panel {i} +{off:#x}", panel + off, size) for i, panel in enumerate(PANELS) for off, size in ((0x4C, 4), (0x87, 1))]


def play(F):
    L.play(F, BASE, "../G/inparty", READS, lambda con: con.read(BASE.BATTLE, 1)[0] != 0)
