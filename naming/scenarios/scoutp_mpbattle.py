import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scoutp_lib", os.path.join(os.path.dirname(__file__), "scoutp_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = L.START


def play(F):
    P = L.Pair(F, "mpbattle")
    try:
        L.to_field(P)
        L.whistle_battle(P)
        P.seq(0, "Down Down Down A", 30)
        P.seq(0, "Down Down A", 24)
        P.seq(0, "A Down A", 20)
        P.seq(0, "B Up A A Down A", 24)
        P.seq(0, "A B B B", 30)
        P.press(1, "A", 60)
        P.seq(1, "Down Down A", 24)
        P.shot("guest_defends")
        P.seq(0, "Up Up Up A Down Down A", 16)
        P.seq(0, "Right A A A", 20)
        P.seq(0, "Down A A A", 20)
        P.shot("round")
        P.wait(900)
        L.finish(P)
    finally:
        P.close()
