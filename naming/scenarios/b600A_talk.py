import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600A_lib", os.path.join(os.path.dirname(__file__), "b600A_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

PAL_COUNT = 0x020F33D8 + 0x71FC
START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}


def play(F):
    log = L.Log(F, "talk")
    host = L.Partner(log, "host.sav", "mp_joined.0.mst")
    try:
        F.run(30)
        hx, hz = host.pos()
        F.move_to(0, tz=hz + 1.1)
        F.move_to(0, tx=hx, tol=0.2)
        F.move_to(0, tz=hz + 1.0, tol=0.2)
        F.hold(0, ["Up"], 2)
        F.run(4)
        F.hold(0, ["A"], 3)
        F.run(360)
        for _ in range(30):
            if F.cons[0].read(PAL_COUNT, 1)[0]:
                break
            F.hold(0, ["A"], 3)
            F.run(60)
        log.write(f"pals {F.cons[0].read(PAL_COUNT, 1)[0]}")
        log.shot("pal")
        host.hold(["Down"], 2)
        F.run(6)
        host.hold(["A"], 3)
        F.run(240)
        log.shot("host_talks")
        for _ in range(8):
            host.hold(["B"], 3)
            F.run(45)
        log.shot("host_closed")
        host.reset()
        for n in range(6):
            F.run(200)
            log.shot(f"lost{n}")
            F.hold(0, ["A"], 4)
    finally:
        log.close()
        host.close()
