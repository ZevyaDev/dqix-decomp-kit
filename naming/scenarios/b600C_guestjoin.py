import importlib.util
import os
import types

_spec = importlib.util.spec_from_file_location("b600C_lib", os.path.join(os.path.dirname(__file__), "b600C_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
A = L.load("b600A_lib")

HOST = os.environ.get("B600C_SIDE", "host") == "host"
OWN, OTHER = ("host", "guest") if HOST else ("guest", "host")
OWN_STATE, OTHER_STATE = (0, 1) if HOST else (1, 0)
START = {"save": f"states/{OWN}.sav", "state": f"states/found_world.{OWN_STATE}.mst"}
TASK = L.resource(0x3B30)
FIELDS = [("isFinished", TASK, 1, 1), ("isQueued", TASK, 2, 1), ("b8", TASK, 8, 1), ("mode", TASK, 9, 1),
          ("step", TASK, 0xA, 1), ("b", TASK, 0xB, 1), ("player", TASK, 0xC, 2), ("name", TASK, 0xE, 13),
          ("members", TASK, 0x1B, 4), ("masks", TASK, 0x1F, 9), ("flags28", TASK, 0x28, 0x10),
          ("displayFlags", TASK, 0x38, 11), ("bgMask", TASK, 0x280, 4), ("control", TASK, 0x284, 1),
          ("block", TASK, 0x288, 4), ("battleManagerQueued", L.resource(0x3718), 2, 1),
          ("eventQueued", L.resource(0x3734), 2, 1),
          ("sessionLost", lambda con: L.u32(con, L.RESOURCES), 0x42E2, 2)]


def play(F):
    watch = L.Watch(F, f"join_{OWN}", FIELDS, ("step",))
    log = types.SimpleNamespace(F=F, cons=[])
    other = A.Partner(log, f"{OTHER}.sav", f"found_world.{OTHER_STATE}.mst")
    guest = other.con if HOST else F.cons[0]

    def shot(tag):
        F.cons.append(other.con)
        try:
            watch.shot(tag)
        finally:
            F.cons.remove(other.con)

    try:
        F.run(60)
        shot("start")
        for press in range(8):
            guest.set_keys(["A"])
            F.run(5)
            guest.set_keys([])
            F.run(120)
            shot(f"a{press}")
        for i in range(10):
            F.run(150)
            shot(f"w{i}")
    finally:
        watch.close()
        other.close()
