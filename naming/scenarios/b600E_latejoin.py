import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b600A_lib", os.path.join(os.path.dirname(__file__), "b600A_lib.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
BATTLE = 0x02114E04
GAME_STATE = 0x020F33D8
SETUP_MEMBERS = 0x022A44E0 + 0x34
PENDING = 0x02388B9C + 0x8E44
OUT = os.path.join(kitpaths.SP, "names", "b600", "E", "latejoin")
HOST_ROUTE = [
    (["Down"], 30), (["Left"], 45), (["Down"], 80), (["Left"], 40), (["Down"], 60), (None, 150),
    (["Down"], 16), (["Right"], 94), (["Down"], 150), (None, 150),
    (["Down"], 180), (["Left"], 180), (["Down", "Left"], 30),
]


class Session:
    def __init__(self, F, out):
        self.F, self.out = F, out
        self.cons = [F.cons[0]]
        self.log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")

    def note(self, tag):
        from PIL import Image
        host, guest = self.cons
        bits = []
        for k in range(4):
            member = struct.unpack("<I", bytes(host.read(GAME_STATE + 8 + 4 * k, 4)))[0]
            bits.append(host.read(member + 0xC2, 1)[0] >> 5 & 1 if A.ram(member) else "-")
        state = [c.read(BATTLE, 1)[0] for c in self.cons]
        members, pending = "-", "-"
        if state[0] == 3:
            members = hex(host.read(SETUP_MEMBERS, 1)[0])
            pending = bytes(host.read(PENDING, 4)).hex()
        spots = [struct.unpack("<3i", bytes(c.read(0x0210A134, 12))) for c in self.cons]
        h, g = [(x / 4096, z / 4096) for x, _, z in spots]
        self.log.write(f"f{host.frames} {tag} host {h[0]:.2f},{h[1]:.2f} battle {state[0]} members {members} "
                       f"pending {pending} +c2bit5 {bits} guest {g[0]:.2f},{g[1]:.2f} battle {state[1]}\n")
        self.log.flush()
        for con, name in zip(self.cons, ("host", "guest")):
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(self.out, f"f{host.frames}_{tag}_{name}.png"))


def play(F):
    out = kitpaths.fresh(OUT)
    os.makedirs(out, exist_ok=True)
    s = Session(F, out)
    guest = A.Partner(s, "guest.sav", "mp_joined.1.mst")

    def until(keys, reached, limit=60):
        for _ in range(limit):
            if reached(*guest.pos()):
                break
            guest.hold(keys, 6)
        F.run(150)

    try:
        F.run(30)
        s.note("start")
        hx, hz = F.pos(0)
        for keys, frames in HOST_ROUTE:
            F.hold(0, keys, frames) if keys else F.run(frames)
        for _ in range(12):
            if F.cons[0].read(BATTLE, 1)[0] == 3:
                break
            F.hold(0, ["Left"], 24)
        bx, bz = F.pos(0)
        s.note("hostwalked")
        F.run(300)
        s.note("hostbattle")
        guest.move_to(hx, hz)
        guest.move_to(3.51, 16.02)
        guest.move_to(0.2, 16.02)
        s.note("inndoor")
        until(["Down"], lambda x, z: z > 25)
        s.note("town")
        guest.move_to(-7.72, 31.73)
        guest.move_to(0.4, 32.12)
        until(["Down"], lambda x, z: x < -30)
        s.note("field")
        guest.move_to(-39.0, bz)
        guest.move_to(bx + 1.0, bz, steps=120)
        s.note("besidehost")
        for n in range(16):
            if s.cons[1].read(BATTLE, 1)[0]:
                break
            x, z = guest.pos()
            keys = (["Right" if x < bx else "Left"] if abs(x - bx) > 0.3 else [])
            keys += (["Down" if z < bz else "Up"] if abs(z - bz) > 0.3 else [])
            guest.hold(keys or ["Left"], 6)
            guest.hold(["A"], 4)
            F.run(50)
            s.note(f"press{n}")
        for n in range(16):
            F.run(60)
            s.note(f"after{n}")
    finally:
        s.log.close()
        guest.close()
