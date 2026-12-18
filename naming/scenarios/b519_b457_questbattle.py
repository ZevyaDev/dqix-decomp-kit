import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LIB = load("b519_lib")
SRC = load("b457_questbattle")
START = SRC.START


def play(F):
    LIB.watch(F, "b457_questbattle")
    SRC.play(F)
