import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
CASE = os.environ.get("B470_CASE", "equip")
MEMBER = int(os.environ.get("B470_MEMBER", "0"))
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b470", CASE))
RESOURCES_SLOT = 0x021D82E4
TASK_ARRAY = 0x36FC
VIEWS = [(0x0, 0x18), (0xBC, 0x18), (0x120, 0x10), (0x138, 4), (0x4E4, 4), (0x4FC, 4), (0x630, 0x18)]


def valid(addr):
    return 0x02000000 <= addr < 0x02400000


class Logger:
    def __init__(self, F, name):
        self.F, self.con = F, F.cons[0]
        self.last = {}
        self.key = None
        self.step = F.run
        os.makedirs(OUT, exist_ok=True)
        self.log = open(os.path.join(OUT, f"{name}.log"), "w", encoding="utf-8")
        F.run = self.run

    def u32(self, addr):
        return struct.unpack("<I", self.con.read(addr, 4))[0]

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        name = f"f{self.con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, name))
        self.log.write(f"f{self.con.frames} shot {name}\n")
        self.log.flush()

    def dump(self):
        resources = self.u32(RESOURCES_SLOT)
        if not valid(resources):
            return
        task = self.u32(resources + TASK_ARRAY + 0xC)
        if not valid(task):
            return
        rows = [("task", task, self.con.read(task + 0x1C, 8))]
        menu = self.u32(task + 0x1C)
        head = None
        if valid(menu):
            for off, size in VIEWS:
                rows.append((f"menu+{off:x}", menu + off, self.con.read(menu + off, size)))
            ui = self.u32(menu)
            if valid(ui):
                rows.append(("ui+df4", ui + 0xDF4, self.con.read(ui + 0xDF4, 4)))
            head = bytes(self.con.read(menu + 0x4E4, 3))
        for tag, addr, raw in rows:
            raw = bytes(raw)
            if self.last.get(tag) != raw:
                self.last[tag] = raw
                self.log.write(f"f{self.con.frames} {tag} @{addr:#x} {raw.hex()}\n")
        task_step = bytes(self.con.read(task + 0x22, 1))[0]
        key = (task_step, head)
        if key != self.key:
            self.key = key
            tail = f"_step{head[0]}_mode{head[1]}_state{head[2]}" if head else ""
            self.shot(f"task{task_step}{tail}")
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


def play(F):
    L = Logger(F, CASE)
    F.run(30)
    L.shot("start")
    tap(F, L, "X", 40, "menu")
    tap(F, L, "Down", 15, "cursor")
    tap(F, L, "A", 90, "members")
    for _ in range(MEMBER):
        tap(F, L, "Down", 20)
    tap(F, L, "A", 400, "loaded")
    tap(F, L, "B", 120, "closed")
    F.run(200)
    L.shot("end")
