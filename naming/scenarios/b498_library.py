import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b498_lib", os.path.join(os.path.dirname(__file__), "b498_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    F.run(30)
    log = L.Log(F, "library")
    log.log.write(f"flag 0x777 {L.flag(F, 0x777)} flag 0x114e {L.flag(F, 0x114E)}\n")
    L.enter_library(F)
    L.face_library_shelf13(F)
    log.shot("shelf13_facing")
    F.hold(0, ["A"], 4)
    for i in range(4):
        F.run(60)
        log.shot("shelf13_a%d" % i)
    L.finish(F, log, "shelf13_fin")
    log.shot("shelf13_end")
    L.face_library_shelf0(F)
    log.shot("shelf0_facing")
    F.hold(0, ["A"], 4)
    for i in range(4):
        F.run(60)
        log.shot("shelf0_a%d" % i)
    L.finish(F, log, "shelf0_fin")
    log.shot("shelf0_end")
    log.close()
