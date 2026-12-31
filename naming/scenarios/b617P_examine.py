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
STEP = L.UI + 0x1D70
BACK = ["Up", "A", "B", "A", "A", "B", "B", "Down", "Down"]


class Run(L.Run):
    def __init__(self, name):
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b617", "P", name))

    def panels(self, F):
        con = F.cons[0]
        line = [f"  f{con.frames} selected {struct.unpack('<i', con.read(SELECTED, 4))[0]} step {con.read(STEP, 1)[0]}"]
        for i in range(4):
            raw = bytes(con.read(PANELS + i * PANEL_SIZE, PANEL_SIZE))
            line.append(f"    panel{i} member {struct.unpack_from('<i', raw, 0x4C)[0]} stack {list(raw[0x10:0x18])} top {raw[0x18]} "
                        f"commandType {raw[0x1C]} target {struct.unpack_from('b', raw, 0x1D)[0]} flags {raw[0x24]:#x} "
                        f"actionId {struct.unpack_from('<H', raw, 0x26)[0]} +0x87 {raw[0x87]} +0x445 {raw[0x445]}")
        with open(os.path.join(self.out, "run.log"), "a") as fh:
            fh.write("\n".join(line) + "\n")

    def press(self, F, key, tag, frames=40):
        L.B.press(F, key)
        F.run(frames)
        self.log(F, f"{tag}_{key}")
        self.panels(F)

    def top(self, F):
        stack = bytes(F.cons[0].read(L.STACK, 9))
        return stack[stack[8]]


RUN = Run("examine")


def examine(F, key, tag):
    RUN.press(F, "A", tag, 150)
    for n in range(8):
        if RUN.top(F) != 10:
            break
        RUN.press(F, key, f"{tag}{n}")


def play(F):
    L.begin(F)
    RUN.log(F, "menu0")
    RUN.panels(F)
    RUN.press(F, "Down", "row")
    examine(F, "A", "first")
    examine(F, "Y", "second")
    for i, key in enumerate(BACK):
        RUN.press(F, key, f"back{i}")
    L.B.press(F, "A")
    for n in range(12):
        F.run(2)
        RUN.log(F, f"flee{n}")
        RUN.panels(F)
    F.run(120)
    RUN.log(F, "end")
