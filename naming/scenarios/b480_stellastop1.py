import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b480_flight", os.path.join(os.path.dirname(__file__), "b480_flight.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START


def play(F):
    B.run_case(F, "stellastop1", (6, 1, 1), 1, [("Down", 20, "down"), ("A", 120, "picked")])
