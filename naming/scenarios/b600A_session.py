import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600A_lib", os.path.join(os.path.dirname(__file__), "b600A_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
BATTLE = 0x02114E04
ROUTE = [
    (["Down"], 30), (["Left"], 45), (["Down"], 80), (["Left"], 40), (["Down"], 60), (None, 150),
    (["Down"], 16), (["Right"], 94), (["Down"], 150), (None, 150),
    (["Down"], 180), (["Left"], 180), (["Down", "Left"], 30),
]


def both(F, log, keys, frames):
    for con in log.cons:
        con.set_keys(keys or [])
    F.run(frames)
    for con in log.cons:
        con.set_keys([])


def play(F):
    log = L.Log(F, "session")
    guest = L.Partner(log, "guest.sav", "mp_joined.1.mst")
    try:
        F.run(30)
        hx, hz = F.pos(0)
        guest.move_to(hx, hz)
        log.shot("gathered")
        for keys, frames in ROUTE:
            both(F, log, keys, frames)
        for _ in range(10):
            if any(con.read(BATTLE, 1)[0] == 3 for con in log.cons):
                break
            both(F, log, ["Left"], 24)
        log.shot("contact")
        F.run(600)
        log.shot("battle")
        guest.reset()
        for n in range(6):
            F.run(200)
            log.shot(f"after{n}")
    finally:
        log.close()
        guest.close()
