import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
GAME_RESOURCES = 0x022A6C28
SUB_SCREEN_DISPLAY = GAME_RESOURCES + 0x36D0
OUT = os.path.join(kitpaths.SP, "names", "b13", "M1", "treasureeye")


def run_dir():
    path = OUT
    n = 2
    while os.path.exists(path):
        path = f"{OUT}.r{n}"
        n += 1
    os.makedirs(path)
    return path


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = run_dir()
    lines = []
    seen = [None]
    step = F.run

    def u32(addr):
        return struct.unpack("<I", con.read(addr, 4))[0]

    def sample():
        display = u32(SUB_SCREEN_DISPLAY)
        if not 0x02000000 <= display < 0x02400000:
            return
        b = con.read(display, 0x9c0)
        state = (display, b[0x12], b[0x779], b[0x780], b[0x9b8], b[0x9ba])
        if state != seen[0]:
            seen[0] = state
            lines.append(f"f{con.frames} display {display:08x} +12 {b[0x12]} +779 {b[0x779]} "
                         f"+780 {b[0x780]} +9b8 {b[0x9b8]} +9ba {b[0x9ba]} first {b[0x784:0x7a0].hex()}")

    def run(frames):
        result = None
        left = frames
        while left > 0:
            n = min(left, 2)
            result = step(n)
            left -= n
            sample()
        return result

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        lines.append(f"f{con.frames} shot {name}")

    def press(key, wait, name=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if name:
            shot(name)

    F.run = run
    try:
        F.run(30)
        shot("start")
        press("X", 60)
        press("Right", 20)
        press("A", 90)
        press("A", 120, "spells")
        press("Right", 40)
        press("Down", 25)
        press("Down", 25, "treasure_eye_row")
        press("A", 120, "cast")
        for n in range(4):
            press("A", 90, f"msg{n}")
        F.close(0)
        F.run(120)
        shot("field_after_cast")
        F.move_to(0, tx=0.0)
        F.walk(0, ["Down"], lambda p: p[1] > 15.5)
        F.hold(0, ["Down"], 60)
        F.run(240)
        shot("outside")
        F.run(240)
        shot("outside_later")
    finally:
        F.run = step
        with open(os.path.join(out, "treasureeye.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
