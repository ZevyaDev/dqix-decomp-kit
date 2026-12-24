import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HORN = load("b511_horn")
START = HORN.START


def play(F):
    load("b601K_beff").watch(F, HORN.play, "beffhorn")
