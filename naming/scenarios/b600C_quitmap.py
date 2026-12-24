import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600C_lib", os.path.join(os.path.dirname(__file__), "b600C_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/grotto.mst"}
TASK = L.resource(0x3B70)
FIELDS = [("isFinished", TASK, 1, 1), ("isQueued", TASK, 2, 1), ("step", TASK, 8, 4), ("list", TASK, 0xC, 8),
          ("allocator", TASK, 0x14, 0x14), ("loadTask", TASK, 0x28, 4),
          ("followed", L.fixed(L.GAME_STATE), 0x63E4, 3)]


def tap(F, watch, key, wait, tag):
    F.hold(0, [key], 3)
    F.run(wait)
    watch.shot(tag)


def play(F):
    watch = L.Watch(F, "quitmap", FIELDS)
    try:
        F.run(30)
        watch.shot("start")
        tap(F, watch, "Y", 150, "y1")
        tap(F, watch, "A", 90, "no")
        tap(F, watch, "A", 90, "no_end")
        F.run(60)
        tap(F, watch, "Y", 150, "y2")
        tap(F, watch, "Down", 30, "down")
        tap(F, watch, "A", 120, "yes")
        tap(F, watch, "A", 120, "yes_end")
        tap(F, watch, "Y", 150, "y3")
    finally:
        watch.close()
