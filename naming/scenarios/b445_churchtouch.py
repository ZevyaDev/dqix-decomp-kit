import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b445_church", os.path.join(os.path.dirname(__file__), "b445_church.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
START = C.START
C.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b445", "churchtouch"))


def play(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    C.mark(F, C.GARREK, 1 | 4, 0)
    C.mark(F, C.NATALIA, 2)
    C.watch(F, 1)
    C.shot(F, "00_marked")
    for i in range(3):
        C.press(F, "A", 90, f"01_talk{i}")
    C.watch(F, 90)
    C.shot(F, "02_menu")
    con = F.cons[0]
    C.write(f"f{con.frames} touch (60, 100)")
    con.touch(60, 100)
    C.watch(F, 4)
    con.touch()
    C.write(f"f{con.frames} release")
    C.watch(F, 60)
    C.shot(F, "03_touch_cancelled")
    for i in range(2):
        C.press(F, "A", 90, f"04_bye{i}")
    C.watch(F, 60)
    C.shot(F, "05_left")
