import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b513_lib", os.path.join(os.path.dirname(__file__), "b513_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}


def play(F):
    L.redig(F, "redigno", ["Down", "A"])
