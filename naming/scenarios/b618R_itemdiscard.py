import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
MENU = 0x02388BAC


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b618", "R", "itemdiscard"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "itemdiscard.log"), "w", encoding="utf-8")

    def shot(tag):
        px = bytes(con.screen())
        name = f"f{con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(out, name))
        window, following, step = struct.unpack("<iii", bytes(con.read(MENU + 0x1BB8, 12)))
        message, message2 = struct.unpack("<hh", bytes(con.read(MENU + 0x1C28, 4)))
        flags = bytes(con.read(MENU + 0x1C2E, 5))
        item = struct.unpack("<h", bytes(con.read(MENU + 0x1C22, 2)))[0]
        log.write(f"{name}: window {window:#x} next {following:#x} step {step} message {message:#x} {message2:#x} "
                  f"item {item:#x} +1c2e {flags[0]} +1c32 {flags[4]}\n")
        log.flush()

    def tap(key, wait, tag=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if tag:
            shot(tag)

    F.run(30)
    tap("X", 60)
    tap("A", 90, "items")
    tap("A", 90, "members")
    tap("Down", 30)
    tap("A", 90, "member_items")
    for round_, downs in enumerate((0, 3, 1)):
        for _ in range(downs):
            tap("Down", 25)
        tap("A", 90, f"r{round_}_commands")
        tap("Down", 25)
        tap("Down", 25, f"r{round_}_discard_cursor")
        tap("A", 120, f"r{round_}_discard")
        for i in range(4):
            if struct.unpack("<i", bytes(con.read(MENU + 0x1BB8, 4)))[0] == 5:
                break
            tap("B", 90, f"r{round_}_b{i}")
    for i in range(5):
        tap("B", 40, f"back{i}")
    log.close()
