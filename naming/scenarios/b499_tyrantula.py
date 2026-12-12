import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("b499_log", os.path.join(os.path.dirname(__file__), "b499_log.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
_spec = importlib.util.spec_from_file_location("event", os.path.join(os.path.dirname(__file__), "event.py"))
E = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E)

START = E.START
BATTLE = 0x02114E04


def play(F):
    log = L.Log(F, "tyrantula")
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
    log.step(120)
    log.shot("event_end")
    log.hold(["Down"], 10)
    log.hold(["Left"], 14)
    for _ in range(20):
        if log.con.read(BATTLE, 1)[0]:
            break
        log.hold(["Up"], 4)
        log.hold(["A"], 4)
        log.step(30)
    log.shot("talk")
    for _ in range(80):
        bm = L.u32(log.con, L.RESOURCES + 0x3718)
        if L.ram(L.u32(log.con, bm + 0x6AC)):
            break
        log.hold(["A"], 4)
        log.step(56)
    log.shot("battle")
    log.step(300)
    log.shot("end")
