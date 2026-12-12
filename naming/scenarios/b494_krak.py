import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b494")
RESOURCES = 0x022A6C28
NODE = RESOURCES + 0x3B44
MENU = 0x021D83EC
ZONE = 0x020FB3F0
OUTNAME = "krak"


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def ptr(v):
    return 0x02000000 <= v < 0x02400000


def status(con):
    node = u32(con, NODE)
    line = "no node"
    if ptr(node):
        t = bytes(con.read(node, 0x4C))
        line = f"node {node:#x} +0 {t[0]} +1 {t[1]} +49 {t[0x49]}"
    m = u32(con, MENU)
    if not ptr(m):
        return line + " | no menu"
    b = bytes(con.read(m, 0x398))
    line += f" | menu {m:#x} state {b[0x38F]} step {b[0x390]} flags {struct.unpack_from('<H', b, 0x394)[0]:#x}"
    sub = struct.unpack_from("<I", b, 0x10)[0]
    line += f" sub {sub:#x}"
    if ptr(sub):
        s = bytes(con.read(sub, 0xAF0))
        i = lambda o: struct.unpack_from("<I", s, o)[0]
        line += (f" state {s[0xADC]} step {s[0xADD]} flags {struct.unpack_from('<H', s, 0xAE2)[0]:#x} "
                 f"task {struct.unpack_from('<i', s, 0xAD4)[0]} +180 {i(0x180):#x} +1a0 {i(0x1A0):#x} +1a4 {i(0x1A4):#x} "
                 f"+1c8 {i(0x1C8):#x} +1cc {i(0x1CC):#x} +1d0 {i(0x1D0):#x} +1d4 {i(0x1D4):#x} +1e0 {i(0x1E0):#x} "
                 f"+12b0 {struct.unpack_from('<i', bytes(con.read(sub + 0x12B0, 4)))[0]}")
        line += f" spr +40 {i(0x224):#x} +4c {struct.unpack_from('<H', s, 0x230)[0]:#x} +50 {s[0x234]}"
        lay = i(0x1C8)
        if ptr(lay):
            lb = bytes(con.read(lay, 0x18))
            groups = struct.unpack_from("<I", lb, 8)[0]
            count = struct.unpack_from("<H", lb, 0x14)[0]
            line += f" lay +8 {groups:#x} +14 {count} +16 {struct.unpack_from('<H', lb, 0x16)[0]}"
            if ptr(groups) and 0 < count < 200:
                gb = bytes(con.read(groups, count * 0x18))
                ids = [struct.unpack_from("<h", gb, n * 0x18)[0] for n in range(count)]
                if 1 in ids:
                    n = ids.index(1)
                    line += f" g1 {n} flags {gb[n * 0x18 + 0x16]:#x}"
                else:
                    line += " g1 none"
        ml = i(0x1D4)
        if ptr(ml):
            mb = bytes(con.read(ml, 0x40))
            line += f" ml +2c {struct.unpack_from('<I', mb, 0x2C)[0]:#x} +38 {mb[0x38]} +3a {mb[0x3A]}"
        bgl = i(0x1CC)
        if ptr(bgl):
            line += f" bgl +1c {bytes(con.read(bgl + 0x1C, 1)).hex()} {bytes(con.read(bgl + 0x3C, 1)).hex()}"
        tw = i(0x1D0)
        if ptr(tw):
            line += f" tw +4 {u32(con, tw + 4):#x}"
    line += f" zone+237c {con.read(ZONE + 0x237C, 1)[0]}"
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
