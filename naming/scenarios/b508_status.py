import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LIB = load("b508_lib")
SRC = load("b13S_status")
START = SRC.START


def play(F):
    LIB.watch(F, "status")
    SRC.play(F)
