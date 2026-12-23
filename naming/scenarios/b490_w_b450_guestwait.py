import importlib.util
import os

_here = os.path.dirname(__file__)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(_here, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


orig = _load("b450_guestwait")
b490_lib = _load("b490_lib")

START = orig.START


def play(F):
    b490_lib.Run(F, "w_b450_guestwait").watch(lambda r: orig.play(F))
