import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b536_common", os.path.join(os.path.dirname(__file__), "b536_common.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
KEYS = "X A A Down Down Down Down A Wait A Down A Down A Down Down Down Down A A A"


def play(F):
    C.run_keys(F, KEYS)
