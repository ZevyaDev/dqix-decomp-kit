import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b480_flight", os.path.join(os.path.dirname(__file__), "b480_flight.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START


def play(F):
    B.run_case(F, "sterling", (15, 3, 1), 0, [("Down", 20, "d0"), ("Down", 20, "d1"), ("Down", 20, "d2"), ("A", 120, "picked")])
