"""b11R1_healfull's start with Garrek's HP lowered to 300 (as b10M3_heal does), then the field menu: X, Misc.,
Heal All, and A through the messages. Frames and the HP log go to $SP/names/b11/R1/healall/."""
import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", "healall")
START = H.START
GARREK = 3
tap = H.tap


def play(F):
    F.run(30)
    F.cons[0].write(H.record(F, GARREK) + 4, struct.pack("<H", 300))
    F.run(10)
    H.shot(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "Right", 20)
    tap(F, "Down", 20)
    tap(F, "Down", 20)
    tap(F, "A", 90, "misc_open")
    tap(F, "A", 150, "healall")
    for i in range(6):
        tap(F, "A", 60, f"advance{i}")
    for i in range(4):
        tap(F, "B", 40, f"back{i}")
