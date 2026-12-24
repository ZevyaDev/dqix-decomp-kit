import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/grotto.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "D", "chests"))
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
ZONE_ENTRY = GAME_STATE + 0x3F8
CHESTS = ZONE + 0x47C
REGULAR = (40001, 41100)
FLOORS_DOWN = 3


def u16(con, addr):
    return struct.unpack("<H", con.read(addr, 2))[0]


def regular(zone):
    return REGULAR[0] <= zone <= REGULAR[1]


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def shot(F, name):
    from PIL import Image
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, f"{name}.png"))


def play(F):
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "chests.log"), "w", encoding="utf-8")
    F.run(30)
    tap(F, "X", 60)
    tap(F, "A", 120)
    tap(F, "Down", 30)
    tap(F, "Down", 30)
    tap(F, "A", 200)
    for _ in range(3):
        tap(F, "Right", 60)
    for _ in range(5):
        tap(F, "Down", 20)
    tap(F, "A", 90)
    tap(F, "A", 120)
    for _ in range(6):
        tap(F, "B", 60)
    F.run(60)
    F.hold(0, ["Up"], 40)
    F.hold(0, ["A"], 4)
    poked = False
    for _ in range(900):
        F.run(1)
        entry = u16(con, ZONE_ENTRY)
        if not poked and regular(entry) and not regular(u16(con, ZONE)):
            con.write(ZONE_ENTRY, struct.pack("<H", entry + FLOORS_DOWN))
            log.write(f"f{con.frames} zone entry {entry} -> poked {entry + FLOORS_DOWN}\n")
            poked = True
    log.write(f"f{con.frames} zone {u16(con, ZONE)}\n")
    chests = struct.unpack("<I", con.read(CHESTS, 4))[0]
    for i in range(3 if 0x02000000 <= chests < 0x02400000 else 0):
        log.write(f"chest {i} {con.read(chests + i * 0x24, 0x24).hex()}\n")
    shot(F, "floor")
    log.close()
