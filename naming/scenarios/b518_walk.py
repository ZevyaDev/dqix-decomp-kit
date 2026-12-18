import os
import struct

import dqix_flows
import kitpaths

START = {"save": "saves/story/013 - Wight Knight Defeated.sav"}
ZONES = 0x020FDD44
OBJECTS = 0x020F33D8 + 8
ZONE = 0x020FB3F0
STEP = 10


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def watch(con, log, last):
    hero = u32(con, OBJECTS)
    if not 0x02000000 <= hero < 0x02400000:
        return
    raw = bytes(con.read(ZONES, 0x318 * 4))
    recs = []
    for k in range(4):
        z = raw[0x318 * k:0x318 * (k + 1)]
        zid, bits, _, _, timer, c, d = struct.unpack_from("<HHHHiBb", z, 0)
        if zid:
            recs.append(f"rec{k} zone {zid} +2 {bits:#06x} +8 {timer} +c {c} nodes {z[0x1A]}")
    slots = []
    for slot in range(0x70, 0x7C):
        obj = u32(con, OBJECTS + slot * 4)
        if 0x02000000 <= obj < 0x02400000 and struct.unpack_from("<H", bytes(con.read(obj, 4)), 2)[0] != 0xFFFF:
            slots.append((hex(slot), struct.unpack_from("<H", bytes(con.read(obj, 4)), 2)[0]))
    x, _, z = struct.unpack("<iii", bytes(con.read(hero + 0x44, 12)))
    zone = struct.unpack("<H", bytes(con.read(ZONE, 2)))[0]
    line = (f"hero x {x / 4096:.2f} z {z / 4096:.2f} zone {zone} +b8 {struct.unpack('<H', bytes(con.read(hero + 0xB8, 2)))[0]} "
            f"+c2 {con.read(hero + 0xC2, 1)[0]:#04x} | {'; '.join(recs)} | slots {slots}")
    if line.split("|", 1)[1] != last[0] or con.frames % 120 < STEP:
        log.write(f"f{con.frames} {line}\n")
        log.flush()
    last[0] = line.split("|", 1)[1]


def play(F):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b518", "b518_walk"))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8") as log:
        last = [""]
        plain = F.run

        def run(frames):
            result = (True, [])
            while frames > 0:
                n = min(STEP, frames)
                result = plain(n)
                frames -= n
                watch(F.cons[0], log, last)
            return result

        F.run = run
        dqix_flows.boot_all(F)
        F.run(300)
        F.close(0)
        F.hold(0, ["Down"], 160)
        F.run(90)
        F.close(0)
        F.walk(0, ["Left"], lambda p: p[0] < 11.7)
        F.walk(0, ["Down"], lambda p: p[1] > 12.0)
        F.walk(0, ["Left"], lambda p: p[0] < 2.2)
        F.walk(0, ["Down"], lambda p: p[1] > 35.0)
        F.move_to(0, tx=0.25)
        F.hold(0, ["Down"], 100)
        F.run(200)
        F.hold(0, ["Down"], 180)
        F.hold(0, ["Left"], 180)
        F.hold(0, ["Down", "Left"], 30)
        F.run(1800)
