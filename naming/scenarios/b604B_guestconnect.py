import importlib.util
import os
import types

import kitpaths

_spec = importlib.util.spec_from_file_location("b600C_lib", os.path.join(os.path.dirname(__file__), "b600C_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
A = L.load("b600A_lib")

START = {"save": "states/guest.sav", "state": "states/found_world.1.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "B", "guestconnect"))
TASK = L.resource(0x3B2C)
WIRELESS = L.fixed(0x020FEFEC)
FIELDS = [("type", TASK, 0, 1), ("isFinished", TASK, 1, 1), ("isQueued", TASK, 2, 1), ("b3", TASK, 3, 1),
          ("step", TASK, 8, 1), ("mac", TASK, 9, 6), ("result", TASK, 0xF, 1), ("player", TASK, 0x10, 1),
          ("time", TASK, 0x12, 2), ("wirelessFc0", WIRELESS, 0xFC0, 4)]


class Watch(L.Watch):
    def __init__(self, F, name, fields, shots=()):
        self.F, self.con, self.fields, self.shots = F, F.cons[0], fields, shots
        self.out = OUT
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, name + ".log"), "w", encoding="utf-8", newline="\n")
        self.last = {}
        self.plain = F.run
        F.run = self.run


def play(F):
    watch = Watch(F, "guestconnect", FIELDS, ("step", "result", "isFinished"))
    host = A.Partner(types.SimpleNamespace(F=F, cons=[]), "host.sav", "found_world.0.mst")
    guest = F.cons[0]
    try:
        F.run(60)
        watch.shot("start")
        for press in range(4):
            guest.set_keys(["A"])
            F.run(5)
            guest.set_keys([])
            F.run(120)
            watch.shot(f"a{press}")
        F.run(300)
        watch.shot("end")
    finally:
        watch.close()
        host.close()
