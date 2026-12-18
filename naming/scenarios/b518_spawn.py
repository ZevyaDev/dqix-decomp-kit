import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
ZONES = 0x020FDD44
OBJECTS = 0x020F33D8 + 8
FRAMES = 2400
STEP = 10


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def shot(con, out, tag):
    from PIL import Image
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(out, f"f{con.frames:05d}_{tag}.png"))


def zone_line(con):
    raw = bytes(con.read(ZONES, 0x318 * 4))
    parts = []
    for k in range(4):
        z = raw[0x318 * k:0x318 * (k + 1)]
        zid, bits, _, _, timer, c, d = struct.unpack_from("<HHHHiBb", z, 0)
        if zid:
            parts.append(f"rec{k} zone {zid} +2 {bits:#06x} +8 {timer} +c {c} +d {d}")
    return "; ".join(parts)


def monsters(con, group):
    out = {}
    for slot in range(0x70 + 12 * group, 0x70 + 12 * group + 12):
        obj = u32(con, OBJECTS + slot * 4)
        if not 0x02000000 <= obj < 0x02400000:
            continue
        raw = bytes(con.read(obj, 0x180))
        mid = struct.unpack_from("<H", raw, 2)[0]
        if mid == 0xFFFF:
            continue
        x, _, z = struct.unpack_from("<iii", raw, 0x44)
        state = struct.unpack_from("<i", raw, 0x130)[0]
        node = struct.unpack_from("<H", raw, 0xB8)[0]
        out[slot] = (mid, round(x / 4096, 2), round(z / 4096, 2), state, node)
    return out


def static(con, log):
    base = ZONES
    count = con.read(base + 0x1A, 1)[0]
    nodes = u32(con, base + 0x1C)
    log.write(f"f{con.frames} graph count {count} nodes {nodes:#x}\n")
    for k in range(count):
        n = bytes(con.read(nodes + 0x10 * k, 0x10))
        links = struct.unpack_from("<I", n, 0xC)[0]
        ids = [con.read(u32(con, links + 4 * j), 1)[0] for j in range(n[2])] if links else []
        x, y, z = struct.unpack_from("<hhh", n, 4)
        log.write(f"node index {k} id {n[0]} +1 {n[1]:#04x} links {n[2]} +3 {n[3]:#04x} x {x} y {y} z {z} neighbours {ids}\n")
    log.write(f"data_020e88a8 {list(struct.unpack('<4i', bytes(con.read(0x020E88A8, 16))))}\n")
    groups = bytes(con.read(base + 0x60, 0xC4))
    log.write(f"groups count {struct.unpack_from('<i', groups, 0xC0)[0]}\n")
    for k in range(struct.unpack_from("<i", groups, 0xC0)[0]):
        g = groups[0x20 * k:0x20 * k + 0x20]
        words = struct.unpack("<8I", g)
        log.write(f"group index {k} id {words[0] & 0xFFFF} entries {words[0] >> 16} +4 {words[1]:#010x} entries {[hex(w) for w in words[2:]]}\n")
    hero = u32(con, OBJECTS)
    log.write(f"hero object {hero:#x} +4 {struct.unpack('<H', bytes(con.read(hero + 4, 2)))[0]} +b8 {struct.unpack('<H', bytes(con.read(hero + 0xB8, 2)))[0]} +c2 {con.read(hero + 0xC2, 1)[0]:#04x}\n")


def play(F):
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b518", "b518_spawn"))
    os.makedirs(out, exist_ok=True)
    seen = {}
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8") as log:
        log.write(f"f{con.frames} {zone_line(con)}\n")
        static(con, log)
        for step in range(FRAMES // STEP):
            F.run(STEP)
            now = monsters(con, 0)
            if now.keys() != seen.keys():
                added = sorted(set(now) - set(seen))
                gone = sorted(set(seen) - set(now))
                log.write(f"f{con.frames} slots added {[hex(s) for s in added]} gone {[hex(s) for s in gone]} {zone_line(con)}\n")
                hero = u32(con, OBJECTS)
                log.write(f"f{con.frames} hero +b8 {struct.unpack('<H', bytes(con.read(hero + 0xB8, 2)))[0]} +c2 {con.read(hero + 0xC2, 1)[0]:#04x}\n")
                for s in added:
                    log.write(f"f{con.frames} new slot {s:#x} id {now[s][0]} x {now[s][1]} z {now[s][2]} state {now[s][3]} node {now[s][4]}\n")
                shot(con, out, "slots")
            seen = now
            if step % 12 == 0:
                x, _, z = struct.unpack("<iii", bytes(con.read(u32(con, OBJECTS) + 0x44, 12)))
                hero = u32(con, OBJECTS)
                log.write(f"f{con.frames} hero x {x / 4096:.2f} z {z / 4096:.2f} +b8 {struct.unpack('<H', bytes(con.read(hero + 0xB8, 2)))[0]} +c2 {con.read(hero + 0xC2, 1)[0]:#04x} {zone_line(con)} slots {sorted((hex(s), v[0]) for s, v in now.items())}\n")
            log.flush()
