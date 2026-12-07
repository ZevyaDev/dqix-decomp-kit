import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
CASE = os.environ.get("B467_CASE", "zoombonk")
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b467", CASE))
RESOURCES_SLOT = 0x021D82E4
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
ZONE_ENTRY = GAME_STATE + 0x3F8
TASK_SLOT = 0x3B20


class Logger:
    def __init__(self, F, name, index=0):
        self.F, self.con = F, F.cons[index]
        self.last = {}
        self.state = None
        self.step = F.run
        os.makedirs(OUT, exist_ok=True)
        self.log = open(os.path.join(OUT, f"{name}.log"), "w", encoding="utf-8")
        F.run = self.run

    def u32(self, addr):
        return struct.unpack("<I", self.con.read(addr, 4))[0]

    def u16(self, addr):
        return struct.unpack("<H", self.con.read(addr, 2))[0]

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{self.con.frames:05d}_{tag}.png"))
        self.log.write(f"f{self.con.frames} shot f{self.con.frames:05d}_{tag}.png\n")
        self.log.flush()

    def note(self, text):
        self.log.write(f"f{self.con.frames} {text}\n")
        self.log.flush()

    def task(self):
        resources = self.u32(RESOURCES_SLOT)
        if not 0x02000000 <= resources < 0x02400000:
            return 0
        return self.u32(resources + TASK_SLOT)

    def dump(self):
        rows = []
        task = self.task()
        if 0x02000000 <= task < 0x02400000:
            rows.append(("task+0", self.con.read(task, 0x44)))
            rows.append(("task+27c", self.con.read(task + 0x27C, 8)))
            resources = self.u32(RESOURCES_SLOT)
            rows.append(("resources+36fc", self.con.read(resources + 0x36FC, 4)))
            node = self.u32(resources + 0x3B8C)
            if 0x02000000 <= node < 0x02400000:
                rows.append(("node3b8c+0", self.con.read(node, 0x10)))
            for index in range(4):
                member = self.u32(GAME_STATE + 8 + 4 * index)
                if 0x02000000 <= member < 0x02400000:
                    rows.append((f"object{index}+120", self.con.read(member + 0x120, 0x10)))
        rows.append(("zone", self.con.read(ZONE, 4)))
        rows.append(("entry", self.con.read(ZONE_ENTRY, 0x20)))
        for tag, raw in rows:
            raw = bytes(raw)
            if self.last.get(tag) != raw:
                self.last[tag] = raw
                self.log.write(f"f{self.con.frames} {tag} {raw.hex()}\n")
        if 0x02000000 <= task < 0x02400000:
            head = bytes(self.con.read(task, 0x20))
            key = (head[1], head[2], head[0x1C])
            if key != self.state:
                self.state = key
                self.shot(f"done{head[1]}_running{head[2]}_state{head[0x1C]}")
        self.log.flush()

    def run(self, n):
        for _ in range(n):
            self.step(1)
            self.dump()


def tap(F, L, key, wait, name=None):
    F.hold(0, [key], 3)
    F.run(wait)
    if name:
        L.shot(name)


def cast_zoom(F, L, picks=0):
    tap(F, L, "X", 60, "menu")
    tap(F, L, "Right", 20)
    tap(F, L, "A", 90, "spells_open")
    tap(F, L, "A", 120, "spells_member")
    tap(F, L, "A", 120, "zoom_list")
    for _ in range(picks):
        tap(F, L, "Down", 20)
    L.shot("zoom_pick")
    tap(F, L, "A", 60, "cast")


def play(F):
    L = Logger(F, CASE)
    F.run(30)
    L.shot("start")
    L.note(f"task node {L.task():#x}")
    cast_zoom(F, L)
    for i in range(8):
        F.run(60)
        L.shot(f"after{i}")
    for i in range(6):
        tap(F, L, "A", 60, f"advance{i}")
    F.run(300)
    L.shot("end")
