import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b486_lib", os.path.join(os.path.dirname(__file__), "b486_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    R = L.Run(F, "p_meditation")
    F.run(30)
    R.shot("start")
    R.open_spells(0)
    L.poke_mp(R.con, 0, 100)
    L.poke_hp(R.con, 0, 300)
    R.pick(0, 7, "meditation")
    R.advance(6)
    for i in range(4):
        R.tap("B", 40, f"back{i}")
    R.F.run(120)
    R.shot("end")
