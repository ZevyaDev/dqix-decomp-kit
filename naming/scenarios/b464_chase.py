import math
import os
import struct

import kitpaths

OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b464", "chase"))
START = {"save": "saves/story/018 - Ragin' Contagion.sav"}
OBJECTS = 0x020F33D8 + 8
FIRST, LAST = 0x70, 0x7B
BATTLE = 0x02114E04
SCENE = 0x02391A50
GAME_STATE = 0x020F33D8
LIGHTING = 0x02107930
THRESHOLDS = 0x0218423C
STEP = 2
FAR, NEAR = 6.0, 2.8
AVOID = 2.0


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def shot(con, name):
    from PIL import Image
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))


def snapshot(con):
    s = {}
    s["scene"] = (f"+0 {u32(con, SCENE):#x} +29c {u32(con, SCENE + 0x29C):#x} +2a0 {u32(con, SCENE + 0x2A0):#x} "
                  f"+2a4 {u32(con, SCENE + 0x2A4):#x} +e20 {u32(con, SCENE + 0xE20):#x} "
                  f"+e24 {con.read(SCENE + 0xE24, 1)[0]} +77f0 {u32(con, SCENE + 0x77F0):#x}")
    pos = []
    for i in range(4):
        x, y, z, c, e = struct.unpack("<iiihh", bytes(con.read(SCENE + 0x5910 + 16 * i, 16)))
        pos.append(f"[{i}] ({x}, {y}, {z}) {c} {e}")
    s["pos5910"] = " ".join(pos)
    setup = u32(con, SCENE + 0x2A0)
    if 0x02000000 <= setup < 0x02400000:
        s["setup"] = bytes(con.read(setup, 0x40)).hex()
    s["thresholds"] = str([round(v, 4) for v in struct.unpack("<5f", bytes(con.read(THRESHOLDS, 20)))])
    timer, index = struct.unpack("<fi", bytes(con.read(LIGHTING + 0x94, 8)))
    s["lighting"] = f"+94 {timer:.2f} +98 {index}"
    party = GAME_STATE + 0x2A04
    s["party"] = f"+f78 {list(bytes(con.read(party + 0xF78, 4)))} +f7c {con.read(party + 0xF7C, 1)[0]}"
    objs = []
    for i in range(4):
        obj = u32(con, OBJECTS + 4 * i)
        if 0x02000000 <= obj < 0x02400000:
            objs.append(f"[{i}] {obj:#x} +44 {struct.unpack('<iii', bytes(con.read(obj + 0x44, 12)))}")
    s["members"] = " | ".join(objs)
    return s


class Logged:
    def __init__(self, F, log):
        self.F, self.log = F, log
        self.cons = F.cons
        self.monsters = {}
        self.last = {}
        self.fighting = False

    def record(self, tag=""):
        con = self.F.cons[0]
        for k, v in snapshot(con).items():
            if self.last.get(k) != v:
                self.log.write(f"f{con.frames} {tag} {k}: {v}\n")
                self.last[k] = v
        self.log.flush()

    def dump(self):
        con = self.F.cons[0]
        self.monsters = {}
        for idx in range(FIRST, LAST + 1):
            obj = struct.unpack("<I", con.read(OBJECTS + idx * 4, 4))[0]
            if not 0x02000000 <= obj < 0x02400000:
                continue
            raw = con.read(obj, 0x188)
            if struct.unpack_from("<H", raw, 2)[0] == 0xFFFF:
                continue
            state = struct.unpack_from("<i", raw, 0x130)[0]
            x, _, z = struct.unpack_from("<iii", raw, 0x44)
            facing = struct.unpack_from("<h", raw, 0xAE)[0]
            self.monsters[idx] = (obj, state, x / 4096, z / 4096, facing, raw[0x13A])
            if state == 10 and not self.fighting:
                self.log.write(f"f{con.frames} monster {idx:#x} state 10 pos ({x / 4096:.2f}, {z / 4096:.2f})\n")

    def run(self, frames):
        while frames > 0:
            n = min(STEP, frames)
            self.F.run(n)
            frames -= n
            self.dump()
            if self.battle():
                if not self.fighting:
                    self.fighting = True
                    shot(self.F.cons[0], "contact")
                self.record()

    def hold(self, i, keys, frames):
        self.cons[i].set_keys(keys)
        self.run(frames)
        self.cons[i].set_keys([])

    def leader(self):
        con = self.F.cons[0]
        obj = struct.unpack("<I", con.read(OBJECTS, 4))[0]
        x, _, z = struct.unpack("<iii", con.read(obj + 0x44, 12))
        return x / 4096, z / 4096

    def battle(self):
        return self.F.cons[0].read(BATTLE, 1)[0] != 0

    def alerted(self):
        return any(m[1] == 10 for m in self.monsters.values())

    def goal(self):
        hx, hz = self.leader()
        best = None
        for idx, (obj, state, x, z, facing, mode) in self.monsters.items():
            if state not in (1, 2) or mode not in (1, 2, 3, 4):
                continue
            a = facing / 4096
            fx, fz = math.sin(a), math.cos(a)
            dx, dz = hx - x, hz - z
            dist = math.hypot(dx, dz)
            ahead = (dx * fx + dz * fz) / dist if dist else 0
            far = (x + FAR * fx, z + FAR * fz)
            near = (x + NEAR * fx, z + NEAR * fz)
            g = near if ahead > 0.85 and dist <= FAR + 0.5 else far
            score = math.hypot(hx - far[0], hz - far[1])
            if best is None or score < best[0]:
                best = (score, idx, g)
        return best

    def step_to(self, gx, gz, tol=0.3):
        x, z = self.leader()
        near = [(math.hypot(mx - x, mz - z), mx, mz) for _, _, mx, mz, *_ in self.monsters.values()]
        near = min(near) if near else None
        if near and near[0] < AVOID:
            gx, gz = x + (x - near[1]) * 4, z + (z - near[2]) * 4
        keys = []
        if abs(x - gx) > tol:
            keys.append("Right" if x < gx else "Left")
        if abs(z - gz) > tol:
            keys.append("Down" if z < gz else "Up")
        if keys:
            self.hold(0, keys, 2)
        else:
            self.run(2)


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as log:
        G = Logged(F, log)
        dqix_flows.boot_all(F)
        F.run(300)
        for _ in range(6):
            F.hold(0, ["A"], 4)
            F.run(200)
        G.dump()
        G.record("field")
        shot(F.cons[0], "field")
        for _ in range(1500):
            if G.alerted() or G.battle():
                break
            best = G.goal()
            if best is None:
                G.run(2)
                continue
            G.step_to(*best[2])
        log.write(f"f{F.cons[0].frames} chase loop ended: alert {G.alerted()} battle {G.battle()}\n")
        for _ in range(300):
            if G.battle():
                break
            G.run(2)
        G.run(300)
        shot(F.cons[0], "intro")
