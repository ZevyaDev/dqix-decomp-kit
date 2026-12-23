import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b498_lib", os.path.join(os.path.dirname(__file__), "b498_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    F.run(30)
    log = L.Log(F, "recipe")
    L.to_library(F)
    log.shot("facing")
    log.log.write(f"flag 0x777 {L.flag(F, 0x777)} flag 0x114e before {L.flag(F, 0x114E)}\n")
    L.log_recipes(F, log, "before")
    L.clear_flag(F, 0x114E)
    log.log.write(f"flag 0x114e cleared {L.flag(F, 0x114E)}\n")
    F.hold(0, ["A"], 4)
    for i in range(4):
        F.run(60)
        log.shot("a%d" % i)
    L.finish(F, log)
    log.shot("end")
    log.log.write(f"flag 0x114e end {L.flag(F, 0x114E)}\n")
    L.log_recipes(F, log, "after")
    log.close()
