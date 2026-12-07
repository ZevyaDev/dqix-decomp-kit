import os
import re
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b450", "zoneload"))
GAME_STATE = 0x020F33D8
ZONE_ENTRY = GAME_STATE + 0x3F8
ZONE = 0x020FB3F0
RESOURCES_SLOT = 0x021D82E4
WATCH = (
    ("resources+0", 0x00, 8),
    ("resources+42e9", 0x42E9, 1),
    ("resources+44ac", 0x44AC, 8),
    ("resources+3a9c", 0x3A9C, 0x60),
)
ZONE_WATCH = (("zone+0", 0x0, 4), ("zone+281f", 0x281F, 1), ("zone+2774", 0x2774, 0x15), ("zone+23a2", 0x23A2, 1))
GAME_STATE_WATCH = (("state+5cac", 0x5CAC, 1), ("state+7f60", 0x7F60, 12))
MUSIC_INDEX = 0x02109BF4 + 0xB8


class Logger:
    def __init__(self, F, name, index=0, step=1):
        self.F, self.index, self.chunk = F, index, step
        self.con = F.cons[index]
        self.last = {}
        self.step = F.run
        os.makedirs(OUT, exist_ok=True)
        self.log = open(os.path.join(OUT, f"{name}.log"), "w", encoding="utf-8")
        F.run = self.run

    def u32(self, addr):
        return struct.unpack("<I", self.con.read(addr, 4))[0]

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{self.con.frames:05d}_{tag}.png"))
        self.log.write(f"f{self.con.frames} shot f{self.con.frames:05d}_{tag}.png\n")

    def note(self, text):
        self.log.write(f"f{self.con.frames} {text}\n")
        self.log.flush()

    def dump(self):
        resources = self.u32(RESOURCES_SLOT)
        rows = [("resources", resources.to_bytes(4, "little"))]
        task = 0
        if 0x02000000 <= resources < 0x02400000:
            task = self.u32(resources + 0x370C)
            rows += [(tag, self.con.read(resources + off, size)) for tag, off, size in WATCH]
        if 0x02000000 <= task < 0x02400000:
            rows.append((f"task@{task:#x}", self.con.read(task, 0x2C)))
            event = self.u32(resources + 0x3734)
            if 0x02000000 <= event < 0x02400000:
                rows.append((f"event@{event:#x}", self.con.read(event, 0x10)))
                rows.append((f"event@{event:#x}+9b", self.con.read(event + 0x9B, 2)))
        rows.append(("entry", self.con.read(ZONE_ENTRY, 0x70)))
        rows += [(tag, self.con.read(ZONE + off, size)) for tag, off, size in ZONE_WATCH]
        rows += [(tag, self.con.read(GAME_STATE + off, size)) for tag, off, size in GAME_STATE_WATCH]
        rows.append(("music", self.con.read(MUSIC_INDEX, 2)))
        current_map = self.u32(ZONE + 8)
        if 0x02000000 <= current_map < 0x02400000:
            rows.append((f"map@{current_map:#x}", self.con.read(current_map, 0x10)))
        leader = self.u32(GAME_STATE + 8 + 4 * self.u32(GAME_STATE + 0x3AC))
        if 0x02000000 <= leader < 0x02400000:
            rows.append((f"leader@{leader:#x}+b8", self.con.read(leader + 0xB8, 0xC)))
            status = self.u32(leader + 0x130)
            if 0x02000000 <= status < 0x02400000:
                rows.append((f"status@{status:#x}", self.con.read(status, 8)))
        state_before = self.last.get("state")
        for tag, raw in rows:
            raw = bytes(raw)
            key = re.sub(r"@0x[0-9a-f]+", "", tag)
            if self.last.get(key) != raw:
                self.last[key] = raw
                self.log.write(f"f{self.con.frames} {tag} {raw.hex()}\n")
        if task and 0x02000000 <= task < 0x02400000:
            head = bytes(self.con.read(task, 0xC))
            state = (head[1], head[3], head[8])
            if state != state_before:
                self.last["state"] = state
                self.shot(f"done{head[1]}_running{head[3]}_state{head[8]}")
        self.log.flush()

    def run(self, frames):
        result = None
        while frames > 0:
            n = min(self.chunk, frames)
            result = self.step(n)
            frames -= n
            self.dump()
        return result


def zone(con):
    return struct.unpack("<H", con.read(ZONE, 2))[0]


def wait_zone(F, L, start, limit, step=6):
    for _ in range(0, limit, step):
        if zone(F.cons[0]) != start:
            break
        F.run(step)
    F.run(240)
    L.note(f"zone {zone(F.cons[0])} pos {F.pos(0)}")


def play(F):
    import dqix_flows
    L = Logger(F, "zoneload")
    dqix_flows.boot_all(F)
    F.run(300)
    L.note(f"booted: zone {zone(F.cons[0])} pos {F.pos(0)}")
    dqix_flows.leave_church(F, 0)
    F.run(150)
    L.note(f"left church: zone {zone(F.cons[0])} pos {F.pos(0)}")
    dqix_flows.church_to_inn(F, 0)
    F.run(240)
    L.note(f"in Quester's Rest: zone {zone(F.cons[0])} pos {F.pos(0)}")
    start = zone(F.cons[0])
    for _ in range(40):
        F.hold(0, ["Down"], 6)
        if zone(F.cons[0]) != start:
            break
    wait_zone(F, L, start, 300)
    F.move_to(0, tz=32.5)
    F.move_to(0, tx=0.3)
    F.move_to(0, tz=35.4)
    F.align(0, tx=0.3)
    start = zone(F.cons[0])
    for _ in range(60):
        F.hold(0, ["Down"], 6)
        if zone(F.cons[0]) != start:
            break
    wait_zone(F, L, start, 300)
    F.run(300)
    L.note("end")
