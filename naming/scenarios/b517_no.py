import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b517_change", os.path.join(os.path.dirname(__file__), "b517_change.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
T = C.T

START = C.START


def play(F):
    L = C.Logger(F, "no")
    T.to_abbot(F, L)
    L.members("before")
    C.menu_to_grid(F, L)
    T.tap(F, L, "Right", 20)
    T.tap(F, L, "Down", 20)
    L.shot("first_pick")
    T.tap(F, L, "A", 60)
    T.until_state(F, L, (3, 3))
    F.run(20)
    L.shot("first_confirm")
    T.tap(F, L, "Down", 20)
    L.shot("no_cursor")
    T.tap(F, L, "A", 60)
    T.until_state(F, L, (3, 1), limit=20)
    F.run(60)
    L.shot("after_no")
    T.tap(F, L, "Down", 20)
    T.tap(F, L, "A", 60)
    T.until_state(F, L, (3, 3))
    F.run(20)
    L.shot("second_confirm")
    T.tap(F, L, "B", 60)
    T.until_state(F, L, (3, 1), limit=20)
    F.run(60)
    L.shot("after_cancel")
    T.tap(F, L, "B", 60)
    T.until_gone(F, L, key="B")
    L.members("after")
    F.run(120)
    L.shot("end")
