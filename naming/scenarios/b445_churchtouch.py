"""Stornway church: cancel the priest's service menu with a touch outside the menu window.

Same start and first steps as b445_church (saves/dq9ds_kheg_aug30.sav; Garrek marked dead and cursed,
Natalia poisoned; A x3 to the priest's service menu), then a 4-frame touch at (60, 100) on the
lower screen, on the Status window left of the service menu, then A x2 through the goodbye. Logs the
church bytes like b445_church (church.log) and saves both screens at each named step.
"""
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
