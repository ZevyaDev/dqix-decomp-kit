import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "D", "menu"))
GAME_MODE = 0x020F33DC
MENU = 0x022A356C
FLAGS = {0x6C: "state", 0x6E: "+0x6e", 0x71: "+0x71", 0x72: "+0x72", 0x73: "+0x73", 0x74: "+0x74", 0x60: "cursor"}


class Log:
    def __init__(self, F):
        self.F, self.con, self.last = F, F.cons[0], {}
        os.makedirs(OUT, exist_ok=True)
        self.out = open(os.path.join(OUT, "menu.log"), "w", encoding="utf-8")

    def write(self, text):
        self.out.write(f"f{self.con.frames} {text}\n")
        self.out.flush()

    def run(self, frames):
        for _ in range(frames):
            self.F.run(1)
            block = self.con.read(MENU, 0x78)
            for off, name in FLAGS.items():
                if self.last.get(off) != block[off]:
                    self.write(f"menu {name} {self.last.get(off)} -> {block[off]}")
                    self.last[off] = block[off]

    def shot(self, name):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{self.con.frames}_{name}.png"))
        self.write(f"shot {name}")


def play(F):
    con = F.cons[0]
    L = Log(F)
    poked = False
    for _ in range(120):
        F.run(1)
        if not poked and con.read(GAME_MODE, 1)[0] == 6:
            con.write(GAME_MODE, bytes([0]))
            poked = True
            L.write("poked game mode 6 -> 0")
    F.hold(0, ["A"], 3)
    F.run(87)
    for _ in range(6):
        F.hold(0, ["Down"], 3)
        F.run(27)
    F.hold(0, ["A"], 3)
    F.run(6050)
    x, y, width, height = struct.unpack("<4h", con.read(MENU + 0x50, 8))
    L.write(f"menu x {x} y {y} width {width} height {height}")
    L.run(30)
    L.shot("list")
    L.write("touch the scroll bar strip")
    con.touch(x + width - 6, y + height // 2)
    L.run(12)
    con.touch()
    L.run(30)
    L.write("touch the third entry")
    con.touch(x + 30, y + 10 * 4 + 5)
    L.run(12)
    L.shot("touched")
    con.touch()
    L.run(30)
    L.shot("released")
    L.out.close()
