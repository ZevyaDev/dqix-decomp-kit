import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scoutp_lib", os.path.join(os.path.dirname(__file__), "scoutp_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = L.START


def play(F):
    P = L.Pair(F, "mpbattle2")
    try:
        L.to_field(P)
        L.whistle_battle(P)
        P.press(0, "A", 30)
        P.seq(0, "Down A A A", 30)
        P.seq(0, "Right A", 30)
        P.seq(0, "Left A", 40)
        P.seq(0, "Right Down A A A", 30)
        P.wait(120)
        P.press(1, "A", 60)
        P.seq(1, "Down A A A", 30)
        P.shot("round1")
        P.wait(600)
        L.finish(P)
    finally:
        P.close()
