import importlib.util
import os


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


W = load("b472_watch")
R = load("b460_records")
START = {"save": "saves/story/084 - Main story completed.sav"}


def play(F):
    W.watch(F, lambda F: R.records(F, "clear", True, 600), "clear")
