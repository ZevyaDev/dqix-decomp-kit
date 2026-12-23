import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
CASE = "cells"
MEMBER = 0
GAME_STATE = 0x020F33D8
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b479", CASE))
RESOURCES_SLOT = 0x021D82E4
TASK_ARRAY = 0x36FC
FIELDS = [(0x3DC4, 1), (0x3DC8, 4), (0x3DA9, 2), (0x3DB8, 1), (0x3DCC, 4), (0x1A30, 1), (0x19BE, 1), (0x19B8, 2),
          (0x128C, 4), (0xDF4, 4), (0xE10, 4), (0xF96, 1), (0xF7C, 4), (0x1240, 4), (0x1A34, 4), (0x1A6C, 4),
          (0x2D90, 2), (0x3DBB, 2), (0x1A38, 20), (0xE84, 0x60)]


def valid(addr):
    return 0x02000000 <= addr < 0x02400000


class Logger:
    def __init__(self, F, name):
        self.F, self.con = F, F.cons[0]
        self.last = {}
        self.step = None
        self.step_run = F.run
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

    def dump(self):
        resources = self.u32(RESOURCES_SLOT)
        if not valid(resources):
            return
        task = self.u32(resources + TASK_ARRAY + 0xC)
        if not valid(task):
            return
        menu = self.u32(task + 0x1C)
        if not valid(menu):
            return
        ui = self.u32(menu)
        if not valid(ui):
            return
        for off, size in FIELDS:
            raw = bytes(self.con.read(ui + off, size))
            if self.last.get(off) != raw:
                self.last[off] = raw
                self.log.write(f"f{self.con.frames} ui+{off:x} {raw.hex()}\n")
        step = bytes(self.con.read(ui + 0x3DC4, 1))[0]
        if step != self.step:
            self.step = step
            self.log.write(f"f{self.con.frames} ui {ui:#x} resources {resources:#x} gameState+0 {self.u32(GAME_STATE):#x} language {bytes(self.con.read(GAME_STATE + 5, 1))[0]}\n")
            self.log.write(f"f{self.con.frames} cells {bytes(self.con.read(ui + 0x2D90, 0x2A0)).hex()}\n")
            for i in (0, 1, 8, 23):
                self.log.write(f"f{self.con.frames} sprite{i} {bytes(self.con.read(ui + 0x3030 + i * 0x88 + 0x1C, 12)).hex()}\n")
            self.shot(f"step{step:02x}")
        self.log.flush()

    def run(self, n):
        for _ in range(n):
            self.step_run(1)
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
