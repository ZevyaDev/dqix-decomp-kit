import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b486_lib", os.path.join(os.path.dirname(__file__), "b486_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    R = L.Run(F, "i_eyeland2")
    F.run(30)
    R.shot("start")
    R.open_spells(0)
    R.pick(1, 2, "eyeland")
    R.advance(3)
    R.tap("B", 40, "back0")
    R.F.run(120)
    R.pick(1, 2, "eyeland2")
    R.advance(6)
    for i in range(4):
        R.tap("B", 40, f"back{i}")
    R.F.run(120)
    R.shot("end")
