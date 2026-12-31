import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L = load("b501_lib")
F1 = load("O1_forced")
START = L.START
SCENE = 0x02391A50
PANELS = L.UI + 0x958
PANEL_SIZE = 0x448
READY_FOR_EIGHT_TURNS = 0x88
COUP = ["Right", "Down", "Down", "A", "A"]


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
                          f"slot {struct.unpack_from('b', raw, 0x1D)[0]} action {struct.unpack_from('<H', raw, 0x26)[0]:#x} "
                          f"member {struct.unpack_from('b', raw, 0x2E)[0]}")
        head = bytes(con.read(L.UI, 0x28))
        step = struct.unpack("b", con.read(SCENE + 0x7712, 1))[0]
        with open(os.path.join(self.out, "run.log"), "a") as fh:
            fh.write(f"  scene step {step} +0xeb4 {con.read(SCENE + 0xEB4, 1)[0]} uiflags {struct.unpack('<H', con.read(L.UI + 0x1D72, 2))[0]:#x} "
                     f"saved actions {[hex(a) for a in struct.unpack_from('<4H', head, 0)]} slots {list(struct.unpack_from('4b', head, 8))} "
                     f"members {list(struct.unpack_from('4b', head, 0xC))} list {[hex(a) for a in struct.unpack_from('<5H', head, 0x10)]} "
                     f"count {head[0x1A]} +0x1b {head[0x1B]} +0x24 {struct.unpack_from('<H', head, 0x24)[0]}\n  panels {' | '.join(panels)}\n")

    def top(self, F):
        stack = bytes(F.cons[0].read(L.STACK, 9))
        return stack[stack[8]]


RUN = Run("coop")


def play(F):
    L.begin(F)
    RUN.note(F, "menu0")
    for member in range(4):
        F1.put(F, F1.stats(F, member) + 0x3B, "<B", READY_FOR_EIGHT_TURNS)
    RUN.note(F, "forced")
    L.B.press(F, "A")
    F.run(40)
    RUN.note(F, "fight")
    for member in range(4):
        for i, key in enumerate(COUP):
            L.B.press(F, key)
            F.run(6 if member == 3 and i == 4 else 40)
            RUN.note(F, f"m{member}k{i}_{key}")
    for n in range(60):
        if RUN.top(F) == 23:
            break
        F.run(20)
        RUN.note(F, f"intro{n}")
    F.run(60)
    RUN.note(F, "list")
    for n in range(4):
        if RUN.top(F) == 100:
            break
        L.B.press(F, "A")
        F.run(2)
        RUN.note(F, f"pick{n}")
        F.run(38)
    for n in range(10):
        F.run(2)
        RUN.note(F, f"vote{n}")
    for n in range(20):
        F.run(40)
        RUN.note(F, f"round{n}")
