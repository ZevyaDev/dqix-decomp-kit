import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b498_lib", os.path.join(os.path.dirname(__file__), "b498_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/story/001 - Observatory.sav"}


def play(F):
    log = L.Log(F, "shelf1")
    L.to_shelf_room(F)
    log.log.write(f"flag 0x777 {L.flag(F, 0x777)}\n")
    L.face_shelf(F, -12.07)
    log.shot("facing")
    F.hold(0, ["A"], 4)
    for i in range(4):
        F.run(60)
        log.shot("a%d" % i)
    L.finish(F, log)
    log.shot("end")
    log.close()
