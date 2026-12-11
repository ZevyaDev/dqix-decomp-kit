import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("battle", os.path.join(HERE, "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
RESOURCES = 0x022A6C28
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b483", "load"))
SCENE = 0x6AC
UI = 0x3760
FIELDS = [(0x908, 4), (0x90C, 4), (0x904, 4), (0x184, 4), (0x1D72, 2), (0x170, 4), (0x174, 4), (0x158, 4),
          (0x15C, 4), (0x168, 2), (0x16C, 1), (0x178, 4), (0x180, 2), (0x182, 2), (0x220, 4), (0x23A, 1)]


def valid(addr):
    return 0x02000000 <= addr < 0x02400000


class Logger:
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        self.last = {}
        self.step = None
        self.listed = False
        self.step_run = F.run
        os.makedirs(OUT, exist_ok=True)
        self.log = open(os.path.join(OUT, "load.log"), "w", encoding="utf-8")
        F.run = self.run

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        name = f"f{self.con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, name))
        self.log.write(f"f{self.con.frames} shot {name}\n")

    def dump(self):
        manager = self.u32(RESOURCES + 0x3718)
        if not valid(manager):
            return
        scene = self.u32(manager + SCENE)
        if not valid(scene):
            return
        ui = scene + UI
        step = self.u32(ui + 0x908)
        for off, size in FIELDS:
            raw = bytes(self.con.read(ui + off, size))
            if self.last.get(off) != raw:
                self.last[off] = raw
                self.log.write(f"f{self.con.frames} ui+{off:x} {raw.hex()}\n")
        if step != self.step:
            self.step = step
            self.log.write(f"f{self.con.frames} ui {ui:#x} manager {manager:#x} step {step}\n")
            if step >= 4 and not self.listed:
                self.listed = True
                table = manager + 0x1C + 0x684
                count = self.u32(table) & 0xFFF
                entries = self.u32(table + 4)
                self.log.write(f"f{self.con.frames} monsters {count}\n")
                for t in range(2):
                    raw = bytes(self.con.read(ui + 0xD0 + t * 0x18, 0x18))
                    self.log.write(f"f{self.con.frames} itemTable {t} {raw.hex()}\n")
                for i in range(count):
                    raw = bytes(self.con.read(entries + i * 0x84, 0x84))
                    self.log.write(f"f{self.con.frames} monster {i} +4 {raw[4:6].hex()} +6 {raw[6:8].hex()} entry {raw.hex()}\n")
            if step == 7:
                for i in range(3):
                    raw = bytes(self.con.read(ui + 0x8A4 + i * 0x20, 0x20))
                    self.log.write(f"f{self.con.frames} layer {i} +1c {raw[0x1C]:02x} +1b {raw[0x1B]:02x}\n")
                for i in range(7):
                    raw = bytes(self.con.read(ui + 0x284 + i * 0xE0, 0xE0))
                    self.log.write(f"f{self.con.frames} window {i} +4 {raw[4:8].hex()} +8 {raw[8:12].hex()}\n")
            self.shot(f"step{step}")
        self.log.flush()

    def run(self, n):
        for _ in range(n):
            self.step_run(1)
            self.dump()


def play(F):
    L = Logger(F)
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    B.wait(F, "menu", lambda: B.round_over(F), 900)
    F.run(120)
    L.shot("menu")
