import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b490_lib", os.path.join(os.path.dirname(__file__), "b490_lib.py"))
b490_lib = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b490_lib)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    def run(r):
        r.F.run(60)
        r.shot("field")
        r.F.hold(0, ["R"], 15)
        r.F.run(120)
        r.shot("turned")
        r.F.hold(0, ["L"], 40)
        r.F.run(120)
        r.shot("turned_back")

    b490_lib.Run(F, "camturn").watch(run)
