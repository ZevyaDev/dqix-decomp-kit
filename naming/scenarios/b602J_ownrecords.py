import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b602", "J", "ownrecords"))
RECORDS_MENU = 0x02171030


def u32(con, address):
    return struct.unpack("<I", bytes(con.read(address, 4)))[0]


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "run.log"), "w", encoding="utf-8")

    def press(key, frames, name=None):
        F.hold(0, [key], 3)
        F.run(frames)
        if not name:
            return
        menu = u32(con, RECORDS_MENU)
        if 0x02000000 <= menu < 0x02400000:
            log.write(f"f{con.frames} {name} menu {menu:#x} +190 {u32(con, menu + 0x190):#x} "
                      f"+194 {u32(con, menu + 0x194):#x} +198 {con.read(menu + 0x198, 1)[0]} "
                      f"+19c {u32(con, menu + 0x19C):#x} "
                      f"summary {bytes(con.read(u32(con, menu + 0x194), 0x18)).hex()}\n")
        else:
            log.write(f"f{con.frames} {name} menu {menu:#x}\n")
        log.flush()
        Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))

    F.run(30)
    press("X", 60)
    press("Right", 20)
    press("Down", 20)
    press("A", 400)
    for _ in range(6):
        press("Down", 30)
    press("A", 300, "pals")
    press("R", 120, "own")
    press("L", 120, "friend")
    log.close()
