import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b603", "F", "organise"))
MENU = 0x02388BAC


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    lines = []

    def tap(key, wait, name=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if name:
            window, following, step = struct.unpack("<iii", con.read(MENU + 0x1BB8, 12))
            cursor = struct.unpack("<h", con.read(MENU + 0x1BF0, 2))[0]
            holder, target = struct.unpack("<bb", con.read(MENU + 0x1C20, 2))
            message, second = struct.unpack("<hh", con.read(MENU + 0x1C28, 4))
            lines.append(f"f{con.frames} {name}: +0x1bb8 {window:#x} +0x1bbc {following:#x} +0x1bc0 {step} "
                         f"+0x1bf0 {cursor} +0x1c20 {holder} +0x1c21 {target} +0x1c28 {message:#x} {second}")
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames}_{name}.png"))

    def press_until(key, window, name):
        for _ in range(6):
            tap(key, 60, name)
            if struct.unpack("<i", con.read(MENU + 0x1BB8, 4))[0] == window:
                break

    try:
        F.run(30)
        tap("X", 60)
        tap("A", 90)
        tap("A", 120, "everyday")
        for _ in range(8):
            tap("Down", 30)
            if struct.unpack("<b", con.read(MENU + 0x1C20, 1))[0] == -1:
                break
        press_until("A", 0xB, "whose")
        for n in range(4):
            tap("Down", 30, f"down{n}")
        press_until("B", 4, "cancel")
        press_until("A", 0xB, "whose_again")
        tap("Down", 30, "on_first_member")
        press_until("A", 0x26, "question")
        F.run(90)
        press_until("B", 0xB, "no")
        for n in range(3):
            tap("B", 60, f"back{n}")
    finally:
        with open(os.path.join(OUT, "organise.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
