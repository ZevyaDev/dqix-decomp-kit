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
    R = L.Run(F, "svg_ayla")
    F.run(30)
    R.shot("start")
    R.open_spells(0)
    R.shot("list0")
    for row in range(8):
        R.note_row(f"page0 row{row}")
        R.tap("Down", 25)
    R.tap("Right", 40)
    R.shot("list1")
    for row in range(8):
        R.note_row(f"page1 row{row}")
        R.tap("Down", 25)
