import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b486_lib", os.path.join(os.path.dirname(__file__), "b486_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}


def play(F):
    with L.Host(F):
        play2(F)


def play2(F):
    R = L.Run(F, "g_pitfall")
    F.run(30)
    R.shot("start")
    R.open_spells(0)
    R.pick(0, 4, "g_pitfall")
    R.advance(4)
    for i in range(3):
        R.tap("B", 40, f"back{i}")
    R.F.run(60)
    R.shot("end")
