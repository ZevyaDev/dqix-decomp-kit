import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b460_records", os.path.join(os.path.dirname(__file__), "b460_records.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

START = {"save": "saves/dq9ds_ayla.sav"}


def play(F):
    R.records(F, "ayla", True, 600)
