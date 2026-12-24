import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b511_lib", os.path.join(os.path.dirname(__file__), "b511_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = L.START


def play(F):
    R = L.Run(F, "horn")
    L.to_flight(R)
    for n in range(2):
        R.press("B", 100, f"closed{n}")
    R.hold(["Up"], 60, 90)
    R.shot("flying")
    for n in range(2):
        R.press("R", 20, f"horn{n}")
        R.wait(180)
        R.shot(f"horn{n}after")
