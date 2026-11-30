import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
MENU = 0x0230FBBC
PART = [("A", 120), ("A", 180), ("Down", 30), ("Down", 30), ("Down", 30), ("A", 150), ("A", 150), ("A", 150),
        ("Up", 40), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150)]
TO_GENDER = [("Down", 30), ("Down", 30), ("A", 150), ("A", 150), ("A", 150)]
STEPS = [("Down", 60), ("Up", 60), ("A", 150), ("Right", 60), ("Right", 60), ("A", 150), ("Down", 60),
         ("Right", 60), ("Up", 60), ("Up", 60), ("Down", 60), ("A", 150), ("Left", 60), ("A", 150), ("A", 150),
         ("A", 150), ("Right", 60), ("A", 150), ("B", 120), ("B", 120)]


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "O5", "recruitcursor"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "recruitcursor.log"), "w", encoding="utf-8", newline="\n")

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{tag}.png"))

    def dump(tag):
        raw = con.read(MENU + 0xBEC, 0x40)
        count, pages, cols, rows = struct.unpack("<4i", raw[0:16])
        major = raw[0x10]
        page, col, row = struct.unpack("<3i", raw[0x14:0x20])
        layout = struct.unpack("<8i", con.read(MENU + 0xC2C, 0x20))
        frame = struct.unpack("<6h", con.read(MENU + 0xC4C, 12))
        step = struct.unpack("<b", con.read(MENU + 0xC58, 1))[0]
        picks = list(con.read(MENU + 0xDA3, 13))
        log.write(f"f{con.frames} {tag}: step {step}; cursor count {count} pages {pages} cols {cols} rows {rows} "
                  f"rowMajor {major} page {page} col {col} row {row} +0x3c {raw[0x3C]} +0x3d {raw[0x3D]}; "
                  f"layout {list(layout)}; frame +0xc4c..+0xc56 {list(frame)}; +0xda3.. {picks}\n")
        log.flush()

    F.run(30)
    for _ in range(3):
        import dqix_flows
        if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
            break
        F.hold(0, ["Down"], 20)
        F.run(20)
    else:
        raise RuntimeError("b14O5_recruitcursor: Patty did not answer")
    for key, wait in PART + TO_GENDER:
        F.hold(0, [key], 3)
        F.run(wait)
    dump("gender")
    shot("00gender")
    for n, (key, wait) in enumerate(STEPS, 1):
        F.hold(0, [key], 3)
        F.run(wait)
        dump(f"{n:02d}{key}")
        shot(f"{n:02d}{key}")
    log.close()
