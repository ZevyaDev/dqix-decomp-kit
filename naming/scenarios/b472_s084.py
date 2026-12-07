import importlib.util
import os


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


W = load("b472_watch")
START = {"save": "saves/story/084 - Main story completed.sav"}


def steps(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    for _ in range(20):
        F.run(60)
        F.hold(0, ["A"], 4)


def play(F):
    W.watch(F, steps, "s084")
