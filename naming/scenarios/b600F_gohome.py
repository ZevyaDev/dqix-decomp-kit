import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600F_lib", os.path.join(os.path.dirname(__file__), "b600F_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}


def play(F):
    import dqix_flows

    log = L.Log(F, "gohome")
    host = L.Partner(F, "host.sav", "mp_joined.0.mst")
    try:
        log.step(120)
        log.shot("start")
        log.fh.write(f"pavo {dqix_flows.pavo_open(F, 0)}\n")
        log.check()
        log.shot("pavo")
        for press in range(12):
            log.press("A", 116)
            log.shot(f"a{press}")
        for n in range(10):
            log.step(90)
            log.shot(f"w{n}")
    finally:
        host.close()
