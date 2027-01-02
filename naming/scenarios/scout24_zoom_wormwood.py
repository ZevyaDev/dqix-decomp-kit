import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scout24_prowllib", os.path.join(os.path.dirname(__file__), "scout24_prowllib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
START = L.START


def play(F):
    L.prowl(F, "wormwood", 1)
