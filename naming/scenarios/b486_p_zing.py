import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b486_lib", os.path.join(os.path.dirname(__file__), "b486_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    R = L.Run(F, "p_zing")
    F.run(30)
    R.shot("start")
    R.open_spells(3)
    R.taps("Down", 3, 25)
    R.shot("p_zing_cursor")
    R.tap("A", 150, "p_zing_target_list")
    R.taps("Down", 1, 40)
    L.poke_bits(R.con, 3, 1)
    L.poke_hp(R.con, 3, 0)
    R.F.run(2)
    R.shot("p_zing_before_cast")
    R.tap("A", 150, "p_zing_cast")
    R.advance(6)
    for i in range(4):
        R.tap("B", 40, f"back{i}")
    R.F.run(120)
    R.shot("end")
