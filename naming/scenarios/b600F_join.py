import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600F_lib", os.path.join(os.path.dirname(__file__), "b600F_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/guest.sav", "state": "states/found_world.1.mst"}
PLAYING = 4


def play(F):
    log = L.Log(F, "join")
    host = L.Partner(F, "host.sav", "found_world.0.mst")
    try:
        log.step(60)
        for press in range(20):
            log.press("A", 116)
            log.shot(f"a{press}")
            if log.event()["queued"]:
                break
        for _ in range(300):
            log.step(4)
            if log.event()["queued"] and log.event()["state"] == PLAYING:
                break
        log.shot("event")
        host.settle(log)
    finally:
        host.close()
