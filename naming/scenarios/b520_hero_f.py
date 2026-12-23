import importlib.util
import os

_spec = importlib.util.spec_from_file_location(
    "b520_hero", os.path.join(os.path.dirname(__file__), "b520_hero.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)

START = H.START


def play(F):
    H.run(F, "hero_f", 1)
