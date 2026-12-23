import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L = load("b496_lib")
S = load("b465_wipe")
START = S.START


def play(F):
    L.Run(F, "b496_tyrantula").watch(lambda r: S.play(F))
