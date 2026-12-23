import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b511_lib", os.path.join(os.path.dirname(__file__), "b511_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = L.START


def play(F):
    R = L.Run(F, "realm")
    L.to_flight(R)
    R.press("Down", 20)
    R.press("A", 120, "no")
    R.press("A", 120, "yes")
    L.tail(R)
