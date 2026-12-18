import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b517_change", os.path.join(os.path.dirname(__file__), "b517_change.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
T = C.T

START = {"save": "saves/story/024 - Master of Nu'Un defeated.sav"}


def play(F):
    import dqix_flows
    L = C.Logger(F, "laura")
    dqix_flows.boot_all(F)
    F.run(300)
    L.shot("boot")
    F.close(0)
    F.run(30)
    F.move_to(0, tx=0)
    T.up_to_abbot(F, L)
    L.members("before")
    for _ in range(60):
        if L.state() is not None:
            break
        T.tap(F, L, "A", 45)
    T.until_state(F, L, (2, 1), wait=45)
    F.run(30)
    L.shot("question")
    T.tap(F, L, "A", 60)
    T.until_state(F, L, (3, 1), wait=45)
    F.run(30)
    L.shot("vocation_grid")
    T.tap(F, L, "Right", 20)
    T.tap(F, L, "Down", 20)
    L.shot("vocation_pick")
    T.tap(F, L, "A", 60)
    T.until_state(F, L, (3, 3))
    F.run(20)
    L.shot("vocation_confirm")
    T.tap(F, L, "A", 60)
    T.until_gone(F, L)
    L.members("after")
    F.run(120)
    L.shot("end")
