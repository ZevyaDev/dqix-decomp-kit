import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M3", "fldmon"))
ZONES = 0x020FDD44
ZONE_SIZE = 0x318
ROUTE = [
    (["Down"], 30), (["Left"], 45), (["Down"], 80), (["Left"], 40), (["Down"], 60), (None, 150),
    (["Down"], 16), (["Right"], 94), (["Down"], 150), (None, 150),
]


def text(con, addr):
    if not 0x02000000 <= addr < 0x02400000:
        return f"{addr:#x}"
    return con.read(addr, 40).split(b"\0", 1)[0].decode("latin-1")


def dump(F, log, tag):
    from PIL import Image
    con = F.cons[0]
    log.write(f"f{con.frames} {tag}\n")
    for i in range(4):
        zone = ZONES + i * ZONE_SIZE
        zone_id, bits = struct.unpack("<HH", con.read(zone, 4))
        head, count = struct.unpack("<II", con.read(zone + 0x304, 8))
        table = struct.unpack("<III", con.read(zone + 0x2F8, 12))
        log.write(f"  zone {i} {zone:#x} id {zone_id} +2 {bits:#x} list +0x304 head {head:#x} count {count} "
                  f"monster table +0x2f8 count {table[0] & 0xFFF} records {table[1]:#x}\n")
        for r in range(table[0] & 0xFFF):
            rec = con.read(table[1] + r * 0x1C, 0x1C)
            first, second = struct.unpack("<II", rec[:8])
            rid = struct.unpack("<h", rec[8:10])[0]
            names = [text(con, table[2] + off) for off in (first, second) if table[2] and off != 0xFFFFFFFF]
            log.write(f"    monster record {r} id {rid} strings {names}\n")
        node, seen = head, 0
        while 0x02000000 <= node < 0x02400000 and seen < 32:
            raw = con.read(node, 0x14)
            nid, b2, b3, flags, scale, sa, sc = struct.unpack("<hBBihhh", raw[:0xE])
            nxt = struct.unpack("<I", raw[0x10:0x14])[0]
            log.write(f"    node {node:#x} id {nid} +2 {b2} +3 {b3} +4 {flags:#x} +8 {scale} +a {sa} +c {sc}\n")
            node, seen = nxt, seen + 1
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{tag}.png"))
    log.flush()


def play(F):
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "fldmon.log"), "w", encoding="utf-8")
    F.run(30)
    dump(F, log, "inn")
    for keys, frames in ROUTE:
        if keys:
            F.hold(0, keys, frames)
        else:
            F.run(frames)
    F.run(120)
    dump(F, log, "western_stornway")
    log.close()
