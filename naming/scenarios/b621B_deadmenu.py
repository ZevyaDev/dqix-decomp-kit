import importlib.util
import os
import struct

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G = load("b601R_giveup")

START = G.START
OUTSIDE = (128, 60)
SECOND_ENTRY = (60, 139)


class Run(G.Run):
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b621", "B", "deadmenu"))
        os.makedirs(self.out, exist_ok=True)
        self.fh = open(os.path.join(self.out, "run.log"), "w", encoding="utf-8", newline="\n")
        self.last = None
        self.step = F.run
        F.run = self.run

    def task(self):
        values = super().task()
        if values:
            raw = bytes(self.con.read(values["node"] + 0x44, 0xC))
            values["+44"] = hex(struct.unpack_from("<I", raw)[0])
            values["+4e"] = struct.unpack_from("<h", raw, 0xA)[0]
        return values

    def tap(self, point, wait):
        self.note(f"touch {point}")
        self.con.touch(*point)
        self.run(4)
        self.con.touch()
        self.run(wait)

    def menu(self):
        for _ in range(100):
            task = self.task()
            if task and task["queued"] and task["step"] >= 5:
                break
            self.run(10)
        self.run(60)
        self.shot("menu_first_entry")
        for key, tag in (("B", "cancelled_by_b"), ("A", "reopened_by_a"), ("Down", "second_entry"), ("Up", "first_entry"),
                         ("A", "first_entry_chosen"), ("A", "reopened_again")):
            self.press(key, 40)
            self.shot(tag)
        self.tap(OUTSIDE, 40)
        self.shot("cancelled_by_touch")
        self.tap(OUTSIDE, 40)
        self.shot("reopened_by_touch")
        self.tap(SECOND_ENTRY, 40)
        self.shot("second_entry_touched")
        self.tap(SECOND_ENTRY, 6)
        self.shot("second_entry_touched_again")
        for n in range(12):
            self.run(60)
            self.shot(f"after{n:02d}")


G.Run = Run
play = G.play
