import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b514_lib", os.path.join(os.path.dirname(__file__), "b514_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}


def play(F):
    R = L.Run(F, "zoom")
    F.run(10)
    R.maplist()
    R.shot("start")
    R.zoom(2, 2, "z1")
    R.F.run(120)
    start = R.zone()
    for i in range(30):
        R.F.hold(0, ["Up"], 30)
        if R.zone() != start:
            break
    R.F.run(400)
    R.shot("inside")
    start = R.zone()
    for i in range(60):
        R.F.hold(0, ["Down"], 30)
        if R.zone() != start:
            break
    R.F.run(400)
    R.shot("end")
