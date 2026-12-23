import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b486_lib", os.path.join(os.path.dirname(__file__), "b486_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    R = L.Run(F, "p_benediction")
    F.run(30)
    R.shot("start")
    R.open_spells(0)
    R.taps("Down", 5, 25)
    R.shot("p_benediction_cursor")
    R.tap("A", 150, "p_benediction_target_list")
    R.taps("Down", 2, 40)
    L.poke_bits(R.con, 3, 4)
    R.F.run(2)
    R.shot("p_benediction_before_cast")
    R.tap("A", 150, "p_benediction_cast")
    R.advance(6)
    for i in range(4):
        R.tap("B", 40, f"back{i}")
    R.F.run(120)
    R.shot("end")
