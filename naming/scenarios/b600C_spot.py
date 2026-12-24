import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600C_lib", os.path.join(os.path.dirname(__file__), "b600C_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
S = L.load("b8M4_spot")
START = S.START
TASK = L.resource(0x3B64)
WINDOW = L.fixed(0x020FEFEC)
FIELDS = [("isFinished", TASK, 1, 1), ("isQueued", TASK, 2, 1), ("step", TASK, 8, 4),
          ("mapBytes", L.fixed(L.GAME_STATE), 0x6450, 4)]


def play(F):
    watch = L.Watch(F, "spot", FIELDS, ("step",))
    try:
        S.play(F)
    finally:
        watch.close()
