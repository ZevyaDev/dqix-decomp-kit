import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b600E_latejoin", os.path.join(os.path.dirname(__file__), "b600E_latejoin.py"))
J = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(J)
A = J.A

START = J.START
OUT = os.path.join(kitpaths.SP, "names", "b602", "F", "joinfields")
STEP = 2


def fields(con):
    manager = A.u32(con, A.u32(con, A.RESOURCES) + 0x3718)
    if not A.ram(manager):
        return {"manager": "none"}
    setup = manager + 0x1C
    out = {"manager state": A.u8(con, manager + 0x6B4), "setup +2c": A.u32(con, setup + 0x2C),
           "setup +30": A.u32(con, setup + 0x30), "setup +2a": A.u8(con, setup + 0x2A),
           "setup +34": hex(A.u8(con, setup + 0x34)), "setup +8": A.u8(con, setup + 8)}
    scene = A.u32(con, manager + 0x6AC)
    battle = A.u32(con, manager + 0x6B0)
    if A.ram(scene) and A.ram(battle):
        out["scene +ea8"] = A.u32(con, scene + 0xEA8)
        out["scene +77d2"] = A.u8(con, scene + 0x77D2)
        out["scene +77d3"] = hex(A.u8(con, scene + 0x77D3))
        out["scene +77d4"] = hex(A.u8(con, scene + 0x77D4))
        out["scene +54bc"] = A.u8(con, scene + 0x54BC)
        out["battle +81b0"] = bytes(con.read(battle + 0x81B0, 4)).hex()
        out["battleUI +1b +20 +24"] = (A.u8(con, scene + 0x377B), hex(A.u32(con, scene + 0x3780)), A.u8(con, scene + 0x3784))
    return out


def play(F):
    out = kitpaths.fresh(OUT)
    os.makedirs(out)
    J.OUT = os.path.join(out, "latejoin")
    log = open(os.path.join(out, "fields.log"), "w", encoding="utf-8", newline="\n")
    plain = F.run
    cons = [F.cons[0]]
    last = {}
    partner = A.Partner

    def poll():
        for i, con in enumerate(cons):
            for tag, now in fields(con).items():
                if now != last.get((i, tag)):
                    log.write(f"f{cons[0].frames} {('host', 'guest')[i]} {tag}: {now}\n")
                    log.flush()
                    last[(i, tag)] = now

    def run(frames):
        result = None
        while frames > 0:
            result = plain(min(STEP, frames))
            frames -= STEP
            poll()
        return result

    def open_partner(*args):
        guest = partner(*args)
        cons.append(guest.con)
        return guest

    F.run = run
    A.Partner = open_partner
    try:
        J.play(F)
    finally:
        A.Partner = partner
        F.run = plain
        log.close()
