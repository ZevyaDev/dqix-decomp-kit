import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
POT = 0x02388BCC
KEYS = [("Down", 40), ("Down", 40), ("Up", 40), ("A", 90), ("Right", 40), ("Right", 40), ("Left", 40),
        ("Left", 40), ("Down", 40), ("A", 90), ("Up", 40), ("A", 90), ("B", 90), ("B", 90), ("B", 90), ("B", 90),
        ("B", 60), ("B", 60), ("B", 60)]


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "O5", "kraktry"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "kraktry.log"), "w", encoding="utf-8", newline="\n")

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{tag}.png"))

    def dump(tag):
        if POT is None:
            log.write(f"f{con.frames} {tag}\n")
            log.flush()
            return
        s16 = lambda off: struct.unpack("<h", con.read(POT + off, 2))[0]
        u8 = lambda off: con.read(POT + off, 1)[0]
        log.write(f"f{con.frames} {tag}: +0x362 {s16(0x362):#x} +0x364 {s16(0x364):#x} +0x370 {s16(0x370):#x} "
                  f"+0x388 {u8(0x388)} +0x389 {u8(0x389)} +0x38b {u8(0x38B)} +0x394 {u8(0x394):#x}\n")
        log.flush()

    def press(key, wait, tag):
        F.hold(0, [key], 3)
        F.run(wait)
        dump(tag)
        shot(tag)

    F.run(30)
    F.move_to(0, tz=9.12)
    F.move_to(0, tx=1.74)
    F.align(0, tx=1.74)
    F.move_to(0, tz=7.92)
    F.hold(0, ["Up"], 2)
    F.run(4)
    for n in range(4):
        press("A", 90, f"talk{n}")
    press("Down", 30, "menu_down")
    press("A", 120, "try")
    for n, (key, wait) in enumerate(KEYS):
        press(key, wait, f"{n:02d}{key}")
    log.close()
