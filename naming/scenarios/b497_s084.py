import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b497_log", os.path.join(os.path.dirname(__file__), "b497_log.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/story/084 - Main story completed.sav"}


def play(F):
    import dqix_flows
    log = L.Log(F, "s084")
    run = F.run

    def watched(n):
        for _ in range(n):
            run(1)
            log.check()

    F.run = watched
    dqix_flows.boot_all(F)
    log.shot("field")
    for _ in range(20):
        log.step(60)
        log.hold(["A"], 4)
    log.shot("end")
