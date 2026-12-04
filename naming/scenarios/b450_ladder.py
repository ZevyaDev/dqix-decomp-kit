import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


A = _load("b450_zoneload")
B = _load("ladder")
START = B.START
OUT = A.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b450", "ladder"))


def play(F):
    L = A.Logger(F, "ladder")
    B.play(F)
    F.run(240)
    L.note(f"end: zone {A.zone(F.cons[0])}")
