import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b467_zoombonk", os.path.join(os.path.dirname(__file__), "b467_zoombonk.py"))
Z = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(Z)

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
PICKS = int(os.environ.get("B467_PICKS", "2"))
OUT = Z.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b467", f"zoomfield{PICKS}"))


def play(F):
    L = Z.Logger(F, "zoomfield")
    F.run(10)
    L.shot("start")
    L.note(f"task node {L.task():#x}")
    Z.cast_zoom(F, L, PICKS)
    for i in range(4):
        Z.tap(F, L, "A", 60, f"advance{i}")
    for i in range(10):
        F.run(60)
        L.shot(f"after{i}")
    F.run(300)
    L.shot("end")
