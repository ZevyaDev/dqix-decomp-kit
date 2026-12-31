import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b501_lib", os.path.join(HERE, "b501_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
START = L.START
PANELS = L.UI + 0x958
PANEL_SIZE = 0x448
SELECTED = L.UI + 0x17C
FLAGS = L.UI + 0x1D72
KEYS = ["A", "B", "A", "Down", "Down", "A", "Down", "Down", "A", "B", "B", "B", "Down", "Down"]


class Run(L.Run):
    def __init__(self, name):
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b617", "P", name))

    def note(self, F, tag):
        con = F.cons[0]
        self.log(F, tag)
        panels = []
        for i in range(4):
            raw = bytes(con.read(PANELS + i * PANEL_SIZE, 0x90))
            panels.append(f"{struct.unpack_from('<i', raw, 0x4C)[0]}:stack{list(raw[0x10:0x11 + raw[0x18]])} type {raw[0x1C]} "
                          f"action {struct.unpack_from('<H', raw, 0x26)[0]} flags {raw[0x24]:#x}")
        with open(os.path.join(self.out, "run.log"), "a") as fh:
            fh.write(f"  selected {struct.unpack('<i', con.read(SELECTED, 4))[0]} uiflags "
                     f"{struct.unpack('<H', con.read(FLAGS, 2))[0]:#x} panels {' | '.join(panels)}\n")


RUN = Run("back")


def play(F):
    L.begin(F)
    RUN.note(F, "menu0")
    for i, key in enumerate(KEYS):
        L.B.press(F, key)
        F.run(40)
        RUN.note(F, f"k{i}_{key}")
    L.B.press(F, "A")
    for n in range(8):
        RUN.note(F, f"flee{n}")
        F.run(2)
    F.run(400)
    RUN.note(F, "end")
