import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b517_change", os.path.join(os.path.dirname(__file__), "b517_change.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
T = C.T

START = C.START


def play(F):
    L = C.Logger(F, "same")
    T.to_abbot(F, L)
    L.members("before")
    C.menu_to_grid(F, L)
    for _ in range(5):
        T.tap(F, L, "Down", 20)
    L.shot("current_vocation")
    T.tap(F, L, "A", 60)
    F.run(200)
    L.shot("same_message")
    T.tap(F, L, "A", 60)
    T.until_state(F, L, (3, 1), limit=30)
    F.run(60)
    L.shot("back_on_grid")
    T.tap(F, L, "Right", 2)
    T.tap(F, L, "A", 60)
    F.run(40)
    L.shot("quick_a")
    T.tap(F, L, "B", 60)
    T.until_gone(F, L, key="B")
    L.members("after")
    F.run(120)
    L.shot("end")
