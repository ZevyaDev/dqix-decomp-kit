import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b480_flight", os.path.join(os.path.dirname(__file__), "b480_flight.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START


def play(F):
    B.run_case(F, "stellahere", (6, 1, 1), 2, [
        ("Down", 20, "down"), ("A", 150, "here"),
        ("Down", 20, "no"), ("A", 200, "undecided"),
        ("Down", 20, "again"), ("A", 150, "here2"),
        ("A", 200, "yes"), ("A", 200, "more")])
