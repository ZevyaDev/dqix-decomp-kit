import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b538_lib", os.path.join(os.path.dirname(__file__), "b538_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
N = "stay"


def play(F):
    L.watch(F, N, 30)
    L.talk(F, N, "00_talk")
    L.until_menu(F, N, "01_menu")
    L.choose(F, N, 0, "02_stay")
    L.until_done(F, N, "03_done")
