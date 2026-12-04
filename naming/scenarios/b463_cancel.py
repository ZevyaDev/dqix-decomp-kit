import importlib.util
import os

_spec = importlib.util.spec_from_file_location(
    "b463_create", os.path.join(os.path.dirname(__file__), "b463_create.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

START = R.START


def play(F):
    R.recruit(F, "cancel", [("Wait", 900), ("B", 400), ("Wait", 1200)])
