import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600A_lib", os.path.join(os.path.dirname(__file__), "b600A_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/found_world.0.mst"}


def play(F):
    log = L.Log(F, "join")
    guest = L.Partner(log, "guest.sav", "found_world.1.mst")
    try:
        F.run(60)
        for press in range(6):
            guest.hold(["A"], 5)
            F.run(120)
            log.shot(f"a{press}")
        for n in range(10):
            F.run(150)
            log.shot(f"w{n}")
    finally:
        log.close()
        guest.close()
