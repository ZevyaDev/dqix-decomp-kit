import importlib.util
import os


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L = load("b600B_lib")

START = {"save": "saves/dq9ds_kheg_aug30.sav"}


def play(F):
    import dqix_flows
    R = L.Run(F, "whistle")
    dqix_flows.boot_all(F)
    F.run(300)
    dqix_flows.leave_church(F, 0)
    F.run(120)
    R.press("X", 60, "menu")
    for i in range(4):
        R.press("A", 90, f"item{i}")
    R.trace(120, ["A"], "use")
    for i in range(6):
        R.trace(90, ["A"], f"page{i}")
    R.shot("disembark")
    for i in range(2):
        R.press("Down", 20, "down")
        R.trace(120, ["A"], f"no{i}")
    R.press("B", 90, "switch")
    R.trace(420, ["A"], "carriage")
