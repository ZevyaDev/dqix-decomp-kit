import importlib.util
import os

D = os.path.dirname(__file__)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(D, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


L = _load("b500_lib")
B = _load("b497_marionette")
START = B.START


def play(F):
    L.wrap(F, "b497_marionette")
    B.play(F)
