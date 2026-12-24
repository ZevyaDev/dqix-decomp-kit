import importlib.util
import os

spec = importlib.util.spec_from_file_location("b601E_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601E_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
BASE = L.load("b458_tagpair")
START = BASE.START
TAG = 0x02388BAC + 0x7E0
STATE = "tag +0x0"
EXCHANGE_STATES = (2, 3, 6, 7)
READS = [(f"tag +{off:#x}", TAG + off, size) for off, size in ((0, 1), (0x718, 1), (0x71C, 4), (0x720, 4), (0x724, 4))]


def play(F):
    L.play(F, BASE, "tagrecord", READS, step=lambda last: 1 if last.get(STATE) in EXCHANGE_STATES else 10)
