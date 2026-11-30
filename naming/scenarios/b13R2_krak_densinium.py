import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
GAME_STATE = 0x020F33D8
TABLE = GAME_STATE + 0x7AC4
ENTRIES = 0x1D7
ALCHEMY_COUNT = GAME_STATE + 0x7AC0
RECORDS_WORD = GAME_STATE + 0x7540 + 0x10
LIST_LAYOUT = 0x0238DEC0
CURSOR = ["Right", "Right", "Left"]
LOG = os.path.join(kitpaths.SP, "names", "b13", "R2", "krak_densinium")


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    run = 1
    while os.path.exists(f"{LOG}.{run}.log"):
        run += 1
    log = open(f"{LOG}.{run}.log", "w", encoding="utf-8", newline="\n")

    def table():
        return struct.unpack(f"<{ENTRIES}H", bytes(con.read(TABLE, 2 * ENTRIES)))

    def counts(tag):
        word = struct.unpack("<I", bytes(con.read(RECORDS_WORD, 4)))[0]
        brews = struct.unpack("<I", bytes(con.read(ALCHEMY_COUNT, 4)))[0]
        words = table()
        log.write(f"f{con.frames} {tag}: {sum(1 for w in words if w >> 2)} used, "
                  f"{sum(1 for w in words if w & 2)} with bit1, alchenomiconCount {word >> 23}, "
                  f"alchemy count {brews}\n")
        for i, w in enumerate(words):
            if (w >> 2) in (0x1C8, 0x1C9):
                log.write(f"  [{i}] {w:#06x} id {w >> 2:#x} bit1 {(w >> 1) & 1} bit0 {w & 1}\n")
        log.flush()
        return words

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            f"{LOG}.{run}.f{con.frames}_{tag}.png")
        cursor = struct.unpack("<h", bytes(con.read(LIST_LAYOUT + 0x36, 2)))[0]
        log.write(f"f{con.frames} shot {tag} cursor text {cursor:#x}\n")
        log.flush()

    def press(key, wait, tag=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if tag:
            shot(tag)

    before = counts("before")
    F.run(30)
    F.move_to(0, tz=9.12)
    F.move_to(0, tx=1.74)
    F.align(0, tx=1.74)
    F.move_to(0, tz=7.92)
    F.hold(0, ["Up"], 2)
    F.run(4)
    for _ in range(5):
        press("A", 90)
    for _ in range(4):
        press("Down", 20)
    press("A", 90, "items")
    for n, key in enumerate(CURSOR):
        press(key, 40, f"cursor{n}")
    press("A", 90, "chosen")
    press("A", 90, "yes")
    F.run(240)
    shot("brewing")
    for n in range(6):
        press("A", 90, f"a{n}")
    after = counts("after")
    for i, (a, b) in enumerate(zip(before, after)):
        if a != b:
            log.write(f"changed [{i}] {a:#06x} -> {b:#06x} id {b >> 2:#x} bit1 {(a >> 1) & 1}->{(b >> 1) & 1} "
                      f"bit0 {a & 1}->{b & 1}\n")
    for _ in range(10):
        press("B", 60)
    F.run(120)
    shot("end")
    log.close()
