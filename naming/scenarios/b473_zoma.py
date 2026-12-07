import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/grotto.mst"}
CASE = os.environ.get("B473_CASE", "zoma")
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b473", CASE))
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
DISPLAY_SLOT = 0x36D0
WORDS = (0x14, 0x18, 0x1C, 0x20, 0x24, 0x30, 0x38, 0x4C, 0x6C, 0x70, 0x74, 0xD4, 0xE0, 0x754,
         0x9D0, 0x9D4, 0x9D8, 0x9DC, 0xA10, 0xA14, 0xA18, 0xA1C)
BYTES = (0x55C, 0x9C1, 0x9C2, 0x9C3, 0x9C4, 0x9C8, 0xE4)


class Logger:
    def __init__(self, F, name):
        self.F, self.con = F, F.cons[0]
        self.last = {}
        self.step = F.run
        os.makedirs(OUT, exist_ok=True)
        self.log = open(os.path.join(OUT, f"{name}.log"), "w", encoding="utf-8")
        F.run = self.run

    def u32(self, addr):
        return struct.unpack("<I", self.con.read(addr, 4))[0]

    def u16(self, addr):
        return struct.unpack("<H", self.con.read(addr, 2))[0]

    def zone(self):
        return self.u16(ZONE)

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{self.con.frames:05d}_{tag}.png"))
        self.note(f"shot f{self.con.frames:05d}_{tag}.png")

    def note(self, text):
        self.log.write(f"f{self.con.frames} {text}\n")
        self.log.flush()

    def display(self):
        resources = self.u32(GAME_STATE)
        if not 0x02000000 <= resources < 0x02400000:
            return 0
        return self.u32(resources + DISPLAY_SLOT)

    def dump(self):
        rows = [("zone", self.zone())]
        display = self.display()
        rows.append(("display", display))
        if 0x02000000 <= display < 0x02400000:
            for off in WORDS:
                rows.append((f"+{off:x}", self.u32(display + off)))
            for off in BYTES:
                rows.append((f"+{off:x}b", self.con.read(display + off, 1)[0]))
            rows.append(("+548", self.con.read(display + 0x548, 0x10).split(b"\0")[0].decode("latin-1")))
            node = self.u32(display + 0x754)
            if 0x02000000 <= node < 0x02400000:
                rows.append(("node", self.con.read(node, 0x14).hex()))
                ids = self.u32(node + 4)
                if 0x02000000 <= ids < 0x02400000:
                    rows.append(("node_ids", self.con.read(ids, 2 * self.con.read(node + 2, 1)[0]).hex()))
        return rows

    def run(self, frames):
        for _ in range(frames):
            self.step(1)
            for key, value in self.dump():
                if self.last.get(key) != value:
                    self.last[key] = value
                    shown = f"{value:#x}" if isinstance(value, int) else value
                    self.note(f"{key} {shown}")


def tap(F, L, key, wait, name=None):
    F.hold(0, [key], 3)
    F.run(wait)
    if name:
        L.shot(name)


def enter(F, L, lo, hi):
    F.run(60)
    F.hold(0, ["Up"], 40)
    F.hold(0, ["A"], 4)
    for _ in range(60):
        if lo <= L.zone() <= hi:
            break
        F.run(10)
    L.note(f"entered zone {L.zone()}")
    for i in range(8):
        F.run(50)
        L.shot(f"inside{i}")


def play(F):
    L = Logger(F, "zoma")
    F.run(10)
    L.shot("start")
    enter(F, L, 41101, 41505)
