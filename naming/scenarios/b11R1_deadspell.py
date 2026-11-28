"""b11R1_healfull's start with Garrek marked dead (his status record's first word gets bit 1 and HP 0, the
way func_020482e0 leaves a member killed by damage), then the field menu: X, Spells & Abilities, Garrek, A.
Frames and the HP log go to $SP/names/b11/R1/deadspell/."""
import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
H.OUT = os.path.join(kitpaths.SP, "names", "b11", "R1", "deadspell")
H.MEMBERS = (("Kheg", 0), ("Garrek", 3))
START = H.START
GARREK = 3
tap = H.tap


def play(F):
    F.run(30)
    rec = H.record(F, GARREK)
    word = struct.unpack("<I", F.cons[0].read(rec, 4))[0]
    F.cons[0].write(rec, struct.pack("<I", word | 1))
    F.cons[0].write(rec + 4, struct.pack("<H", 0))
    F.run(10)
    H.shot(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "Right", 20)
    tap(F, "A", 90, "spells_open")
    tap(F, "Down", 20, "garrek_cursor")
    tap(F, "A", 90, "garrek_pick")
    for i in range(3):
        tap(F, "A", 60, f"advance{i}")
    for i in range(3):
        tap(F, "B", 40, f"back{i}")
