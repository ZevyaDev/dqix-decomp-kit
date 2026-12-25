import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b607", "L", "equipbag"))
RESOURCES_SLOT = 0x021D82E4
EQUIP_TASK = 0x3708
FIELDS = [(0x1A34, 4), (0x2D90, 2), (0x3D78, 4), (0x3D98, 16), (0x3DA8, 3), (0x3DB8, 8), (0x3DCC, 4), (0x3DD0, 4),
          (0x3DD4, 8), (0x3DDC, 4), (0x3DE0, 2), (0x3DF4, 8), (0x3DFC, 8)]
MENU_FIELDS = [(0x4FC, 4), (0x634, 2)]
SELECT = "Select"


class Logger:
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        self.last = {}
        self.step_run = F.run
        os.makedirs(OUT, exist_ok=True)
        self.log = open(os.path.join(OUT, "equipbag.log"), "w", encoding="utf-8", newline="\n")
        F.run = self.run

    def u32(self, addr):
        return struct.unpack("<I", self.con.read(addr, 4))[0]

    def follow(self, addr):
        value = self.u32(addr)
        return value if 0x02000000 <= value < 0x02400000 else 0

    def note(self, name, raw):
        if self.last.get(name) != raw:
            self.last[name] = raw
            self.log.write(f"f{self.con.frames} {name} {raw.hex()}\n")

    def dump(self):
        resources = self.follow(RESOURCES_SLOT)
        task = resources and self.follow(resources + EQUIP_TASK)
        menu = task and self.follow(task + 0x1C)
        ui = menu and self.follow(menu)
        if not ui or self.con.read(ui + 0x3DC4, 1)[0] != 0xFF:
            return
        for off, size in MENU_FIELDS:
            self.note(f"menu+{off:x}", bytes(self.con.read(menu + off, size)))
        for off, size in FIELDS:
            self.note(f"ui+{off:x}", bytes(self.con.read(ui + off, size)))
        cells = struct.unpack("<" + "hbB24x" * 24, self.con.read(ui + 0x2D90, 24 * 0x1C))
        text = " ".join(f"{cells[i] & 0xffff:x}x{cells[i + 1]}" for i in range(0, 72, 3))
        if self.last.get("cells") != text:
            self.last["cells"] = text
            self.log.write(f"f{self.con.frames} cells {text}\n")
        self.log.flush()

    def run(self, n):
        for _ in range(n):
            self.step_run(1)
            self.dump()

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        name = f"f{self.con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, name))
        self.log.write(f"f{self.con.frames} shot {name}\n")

    def press(self, key, wait):
        self.log.write(f"f{self.con.frames} press {key}\n")
        self.F.hold(0, [key], 3)
        self.run(wait)
        self.shot(key)

    def tap(self, x, y, wait):
        self.log.write(f"f{self.con.frames} touch {x} {y}\n")
        self.con.touch(x, y)
        self.run(4)
        self.con.touch()
        self.run(wait)
        self.shot(f"touch_{x}_{y}")


def play(F):
    L = Logger(F)
    F.run(30)
    for key, wait in (("X", 60), ("Down", 20), ("A", 90), ("A", 300)):
        L.press(key, wait)
    for x, y in ((64, 60), (64, 96), (40, 110), (90, 110), (64, 150), (4, 4), (190, 34)):
        L.tap(x, y, 110)
        if L.last["ui+3db8"][0]:
            L.press("B", 110)
    L.press("Down", 20)
    L.press("A", 120)
    L.press("Down", 30)
    L.press("A", 60)
    L.press("Down", 20)
    L.press("A", 60)
    L.press("Right", 20)
    L.press("Down", 20)
    L.press("A", 60)
    for _ in range(4):
        L.press(SELECT, 90)
    for _ in range(2):
        L.press("A", 60)
        L.press("Down", 20)
        L.press("Down", 20)
        L.press("A", 90)
        L.press("Up", 20)
        for _ in range(4):
            L.press("A", 90)
            if L.last["ui+3db8"][0] == 4 and L.last["ui+3dd0"][1] == 0:
                break
        L.press("Right", 20)
    for _ in range(4):
        L.press("B", 90)
    L.log.close()
