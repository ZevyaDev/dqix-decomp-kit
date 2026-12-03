"""Field monster alert. The leader walks round to the front of a wandering monster (a point 6 units
along its facing +0xAE, radians in fx32, then 2.8 units; it steps away from any monster closer than
2 units) so that the monster's party search (2 s after leaving state 0) finds the leader and the
monster enters state 10 (the '!' over its head). Then 300 more frames (B444_AFTER).
B444_SET picks the run (default flee):
  flee    states/field_battle.mst (Kheg's Lv88 party): first the C8_battle_defend battle with the
          she-slime (touch, defend, attack, back to the field), then the approach; the monster runs (state 6).
  chase   saves/story/018 (quick save, Quarantomb L1, Laura's early party): boot, the approach; the
          monster chases the leader (state 4) and touches the party.
  vanish  states/field_battle.mst: the C8_battle_defend battle, then Kheg casts Vanish from the field menu
          (the b11R1_vanish presses), then the approach with Vanish active.
Every field monster object (GameState objects 0x70-0x7B) is logged every 2 frames: state +0x130,
previous state +0x134, stateTime +0x14C, +0x150, search wait +0x154, target object +0x166, +0x16C,
+0x170, +0x174, +0x17A-+0x17D, +0x138-+0x13C, +0x140, +0x184 and its +0xA/+0xC, motion +0xBE, speeds
+0xB0/+0xB2/+0xB4, facing +0xAE and position +0x44/+0x4C; with each line the leader (GameState object 0):
position +0x44/+0x4C, animation +0xC0, +0xC3, status record (+0x130) word +0, base stats (+0x134) attack
+0x34 / defense +0x36, and the member record (+0x150) bytes +0x56C/+0x56D. Screens are kept whenever a
monster's state changes and every 4 frames while a monster is in state 10. No memory is written."""
import math
import os
import struct

import kitpaths

OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b444", "fldalert"))
HERE = os.path.dirname(os.path.abspath(__file__))
SET = os.environ.get("B444_SET", "flee")
SAVE = "saves/story/018 - Ragin' Contagion.sav" if SET == "chase" else None
START = {"save": SAVE} if SAVE else {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
OBJECTS = 0x020F33D8 + 8
FIRST, LAST = 0x70, 0x7B
BATTLE = 0x02114E04
STEP = 2
FAR, NEAR = 6.0, 2.8
AVOID = 2.0
AFTER = int(os.environ.get("B444_AFTER", "300"))


def shot(con, name):
    from PIL import Image
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, name))


class Logged:
    def __init__(self, F, log):
        self.F, self.log, self.seen = F, log, {}
        self.cons = F.cons
        self.monsters = {}

    def dump(self):
        con = self.F.cons[0]
        changed, alert = False, False
        hx, hz = self.leader()
        self.monsters = {}
        for idx in range(FIRST, LAST + 1):
            obj = struct.unpack("<I", con.read(OBJECTS + idx * 4, 4))[0]
            if not 0x02000000 <= obj < 0x02400000:
                self.seen.pop(idx, None)
                continue
            raw = con.read(obj, 0x188)
            mid = struct.unpack_from("<H", raw, 2)[0]
            if mid == 0xFFFF:
                continue
            state, prev = struct.unpack_from("<ii", raw, 0x130)
            x, y, z = struct.unpack_from("<iii", raw, 0x44)
            facing = struct.unpack_from("<h", raw, 0xAE)[0]
            t14c, c150, t154 = struct.unpack_from("<iii", raw, 0x14C)
            node, target = struct.unpack_from("<HH", raw, 0x164)
            p16c, h170 = struct.unpack_from("<Ii", raw, 0x16C)
            r174 = struct.unpack_from("<h", raw, 0x174)[0]
            v140 = struct.unpack_from("<i", raw, 0x140)[0]
            b0, b2, b4 = struct.unpack_from("<HHH", raw, 0xB0)
            data = struct.unpack_from("<I", raw, 0x184)[0]
            da, dc = struct.unpack("<HH", con.read(data + 0xA, 4)) if 0x02000000 <= data < 0x02400000 else (-1, -1)
            self.monsters[idx] = (obj, state, x / 4096, z / 4096, facing, t154, raw[0x13A], raw[0x17B])
            self.log.write(
                f"f{con.frames} obj {idx:#x} @{obj:#x} id {mid:#x} state {state} prev {prev} +14c {t14c} "
                f"+150 {c150} +154 {t154} +164 {node} +166 {target} +16c {p16c:#x} +170 {h170} +174 {r174} "
                f"+17a {raw[0x17a]} +17b {raw[0x17b]} +17c {raw[0x17c]} +17d {raw[0x17d]:#x} "
                f"+138 {raw[0x138]} +139 {raw[0x139]} +13a {raw[0x13a]} +13b {raw[0x13b]} +13c {raw[0x13c]} "
                f"+140 {v140} +184 {data:#x} (+a {da}, +c {dc}) motion {raw[0xbe]} +b0 {b0:#x} +b2 {b2:#x} +b4 {b4:#x} +ae {facing & 0xffff:#x} "
                f"pos ({x / 4096:.2f}, {y / 4096:.2f}, {z / 4096:.2f}) leader ({hx:.2f}, {hz:.2f}) {self.leader_stats()}\n")
            if self.seen.get(idx) != state:
                changed = True
            if state == 10:
                alert = True
            self.seen[idx] = state
        if changed or (alert and con.frames % 4 == 0):
            shot(con, f"f{con.frames}.png")
        self.log.flush()

    def run(self, frames):
        while frames > 0:
            n = min(STEP, frames)
            self.F.run(n)
            frames -= n
            self.dump()

    def hold(self, i, keys, frames):
        self.cons[i].set_keys(keys)
        self.run(frames)
        self.cons[i].set_keys([])

    def leader(self):
        con = self.F.cons[0]
        obj = struct.unpack("<I", con.read(OBJECTS, 4))[0]
        x, _, z = struct.unpack("<iii", con.read(obj + 0x44, 12))
        return x / 4096, z / 4096

    def leader_stats(self):
        con = self.F.cons[0]
        obj = struct.unpack("<I", con.read(OBJECTS, 4))[0]
        raw = con.read(obj, 0x154)
        status, stats, member = (struct.unpack_from("<I", raw, o)[0] for o in (0x130, 0x134, 0x150))
        attack, defense = struct.unpack("<HH", con.read(stats + 0x34, 4))
        flags = struct.unpack("<I", con.read(status, 4))[0]
        m56c = con.read(member + 0x56C, 2)
        return (f"attack {attack} defense {defense} +c0 {raw[0xc0]} +c3 {raw[0xc3]} status {flags:#x} "
                f"member +56c {m56c[0]} +56d {m56c[1]}")

    def battle(self):
        return self.F.cons[0].read(BATTLE, 1)[0] != 0

    def alerted(self):
        return any(m[1] == 10 for m in self.monsters.values())

    def goal(self):
        hx, hz = self.leader()
        best = None
        for idx, (obj, state, x, z, facing, wait, mode, caught) in self.monsters.items():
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


def load(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def press(G, key, wait):
    G.hold(0, [key], 3)
    G.run(wait)


def cast_vanish(G):
    press(G, "X", 60)
    press(G, "Right", 20)
    press(G, "A", 90)
    press(G, "A", 120)
    press(G, "Right", 40)
    for _ in range(3):
        press(G, "Down", 25)
    shot(G.F.cons[0], f"f{G.F.cons[0].frames}_vanish_cursor.png")
    press(G, "A", 150)
    for _ in range(5):
        press(G, "A", 60)
    for _ in range(4):
        press(G, "B", 40)
    G.run(120)
    shot(G.F.cons[0], f"f{G.F.cons[0].frames}_after_vanish.png")


def play(F):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "fldalert.log"), "w", encoding="utf-8") as log:
        G = Logged(F, log)
        log.write(f"set {SET}\n")
        if SAVE:
            import dqix_flows
            dqix_flows.boot_all(F)
            F.run(300)
            for _ in range(6):
                F.hold(0, ["A"], 4)
                F.run(200)
        G.dump()
        if SET in ("flee", "vanish"):
            load("C8_battle_defend").play(G)
            log.write(f"f{F.cons[0].frames} C8 battle over\n")
        if SET == "vanish":
            cast_vanish(G)
            log.write(f"f{F.cons[0].frames} Vanish cast, menu closed\n")
        if not SAVE:
            G.hold(0, ["Right"], 30)
        for _ in range(int(os.environ.get("B444_STEPS", "1500"))):
            if G.alerted() or G.battle():
                break
            best = G.goal()
            if best is None:
                G.run(2)
                continue
            G.step_to(*best[2])
        log.write(f"f{F.cons[0].frames} chase loop ended: alert {G.alerted()} battle {G.battle()}\n")
        G.run(AFTER)
