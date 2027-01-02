import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scout24b_lib", os.path.join(os.path.dirname(__file__), "scout24b_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
START = {"save": "saves/story/048 - The Dreadmaster.sav"}


def play(F):
    L.quick(F)
    L.prowl(F, "swinedimples", rounds=8, battles=4)
