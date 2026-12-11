import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b478")
RESOURCES = 0x022A6C28
NODE = RESOURCES + 0x3B44
OUTNAME = "krak_yes"


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def ptr(v):
    return 0x02000000 <= v < 0x02400000


def status(con):
    node = u32(con, NODE)
    if not ptr(node):
        return "no node"
    t = bytes(con.read(node, 0x4C))
    line = (f"node {node:#x} +0 {t[0]} +1 {t[1]} +1c {struct.unpack_from('<I', t, 0x1C)[0]:#x} +30 {t[0x30]} "
            f"+31 {t[0x31]} +34 {struct.unpack_from('<I', t, 0x34)[0]:#x} +38 {struct.unpack_from('<I', t, 0x38)[0]:#x} "
            f"+3c {struct.unpack_from('<I', t, 0x3C)[0]:#x} +40 {struct.unpack_from('<I', t, 0x40)[0]:#x} "
            f"+44 {struct.unpack_from('<I', t, 0x44)[0]:#x} +48 {t[0x48]} +49 {t[0x49]} +4a {t[0x4A]}")
    return line


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(OUT, OUTNAME))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    last = [None]

    def wait(frames):
        for _ in range(frames):
            F.run(1)
            line = status(con)
            if line != last[0]:
                log.write(f"f{con.frames} {line}\n")
                log.flush()
                last[0] = line

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        log.write(f"f{con.frames} shot {name}\n")

    def press(key, frames, name):
        if key:
            F.hold(0, [key], 3)
            log.write(f"f{con.frames} press {key}\n")
        wait(frames)
        if name:
            shot(name)

    wait(30)
    F.move_to(0, tz=9.12)
    F.move_to(0, tx=1.74)
    F.align(0, tx=1.74)
    F.move_to(0, tz=7.92)
    F.hold(0, ["Up"], 2)
    wait(4)
    for n in range(2):
        press("A", 90, f"talk{n}")
    press("A", 300, "yes")
    press("A", 120, "recipes")
    press("B", 90, "back")
    for n in range(8):
        if bytes(con.read(u32(con, NODE) + 1, 1))[0]:
            break
        press("B", 90, f"leave{n}")
    for n in range(4):
        press(None, 120, f"after{n}")
    press("A", 90, "bye")
    press("A", 300, "end")
    log.close()
