import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b497_log", os.path.join(os.path.dirname(__file__), "b497_log.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
_spec = importlib.util.spec_from_file_location("event", os.path.join(os.path.dirname(__file__), "event.py"))
E = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E)

START = E.START


def play(F):
    log = L.Log(F, "marionette")
    log.hold(["A"], 4)
    for _ in range(30):
        if E.slot0(F) == E.EVENT_OVERLAY:
            break
        log.step(4)
    for _ in range(80):
        log.step(56)
        if E.slot0(F) != E.EVENT_OVERLAY:
            break
        log.hold(["A"], 4)
    log.shot("ov001_gone")
    for _ in range(4):
        log.step(30)
        log.shot("after")
