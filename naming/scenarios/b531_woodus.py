import importlib.util
import json
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b517_change", os.path.join(os.path.dirname(__file__), "b517_change.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
T = C.T

START = C.START
HUB = 0x021539A0
HUB_SIZE = 0x810
MEMBER_DOWNS = 0
CASE = "woodus"


class Logger(T.Logger):
    def __init__(self, F, case):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b531", case))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, f"{case}.log"), "w", encoding="utf-8")
        self.last = {}
        self.live = False
        self.later = []
        self.cover = {}
        self.step = F.run
        F.run = self.run
        self.con.coverage(True)

    dump = C.Logger.dump
    members = C.Logger.members

    def panel(self):
        pcs = sorted(p - HUB for p in self.con.take_coverage() if HUB <= p < HUB + HUB_SIZE)
        o = self.abbey()
        if not o:
            return
        pv = self.u32(o + 4)
        if not 0x02000000 <= pv < 0x02400000:
            return
        view = bytes(self.con.read(pv, 0x60))
        if view != self.last.get("panel"):
            self.last["panel"] = view
            self.note(f"panel {pv:#x} +0 {view.hex()}")
        if pcs:
            new = [p for p in pcs if p not in self.cover]
            for p in pcs:
                self.cover[p] = self.cover.get(p, 0) + 1
            if new:
                self.note("hub new pcs " + " ".join(f"{p:x}" for p in new))

    def run(self, n):
        for _ in range(n):
            self.step(1)
            self.dump()
            self.panel()
            while self.later and self.later[0][0] <= self.con.frames:
                self.shot(self.later.pop(0)[1])

    def finish(self):
        with open(os.path.join(self.out, "hub_coverage.json"), "w", encoding="utf-8") as fh:
            json.dump({f"{p:x}": n for p, n in sorted(self.cover.items())}, fh)


def browse(F, L):
    L.shot("grid_first")
    for key in ["Down"] * 5 + ["Right"] + ["Up"] * 5:
        T.tap(F, L, key, 45)
        L.shot(f"after_{key}")


def play(F):
    L = Logger(F, CASE)
    T.to_abbot(F, L)
    L.members("before")
    C.menu_to_grid(F, L, MEMBER_DOWNS)
    browse(F, L)
    T.tap(F, L, "B", 60)
    T.until_gone(F, L, key="B")
    F.run(120)
    L.shot("end")
    L.finish()
