import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b513_lib", os.path.join(os.path.dirname(__file__), "b513_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}


def play(F):
    R = L.Run(F, "diggarrek", 0x02388B9C)
    F.run(30)
    R.shot("start")
    R.open_spells(1)
    R.shot("list")
    R.taps("Down", 2, 25)
    R.shot("pitfall_cursor")
    R.tap("A", 90, "pitfall_a")
    for i in range(10):
        R.tap("A", 60, f"a{i}")
    R.F.run(300)
    R.shot("end")
