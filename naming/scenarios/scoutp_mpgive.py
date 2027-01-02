import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scoutp_lib", os.path.join(os.path.dirname(__file__), "scoutp_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = L.START


def play(F):
    P = L.Pair(F, "mpgive")
    try:
        P.seq(1, "X A A A Down A Down A Down A A", 30)
        P.shot("ask")
        P.press(1, "A", 120)
        P.wait(120)
        P.shot("offer")
        P.press(0, "A", 100)
        P.press(0, "A", 30)
        P.press(1, "A", 30)
        P.seq(1, "B B B B B", 16)
        P.press(0, "A", 20)
        P.shot("given")
        P.press(0, "X", 20)
        P.seq(0, "Right Down Down A", 16)
        P.seq(0, "Down Down Down Down Down Down Down A", 20)
        P.wait(200)
        P.shot("call_to_arms")
    finally:
        P.close()
