import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b463_create", os.path.join(os.path.dirname(__file__), "b463_create.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
KEYS = B.CREATE[:7] + [("Up", 60), ("Left", 60), ("Left", 60), ("A", 200), ("A", 200), ("A", 200),
                       ("Up", 60), ("Left", 60), ("A", 200), ("A", 200), ("B", 200), ("A", 200), ("A", 200)]


def play(F):
    B.recruit(F, "eyetabs", KEYS)
