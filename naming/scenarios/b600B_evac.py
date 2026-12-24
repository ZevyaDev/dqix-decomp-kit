import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600B_lib", os.path.join(os.path.dirname(__file__), "b600B_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/story/018 - Ragin' Contagion.sav"}


def cast(R, name):
    R.keys("X Right A A Down")
    R.trace(150, ["A"], name + "_cast", 15)
    R.trace(600, ["A"], name + "_after", 30)


def play(F):
    import dqix_flows
    R = L.Run(F, "evac")
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(8):
        if R.zone():
            break
        F.hold(0, ["A"], 4)
        F.run(200)
    F.run(500)
    R.shot("field")
    cast(R, "dungeon")
    F.run(300)
    R.shot("outside")
    cast(R, "field")
