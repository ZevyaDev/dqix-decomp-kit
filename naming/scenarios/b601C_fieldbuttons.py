import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
RESOURCES = 0x022A6C28


def play(F):
    from PIL import Image

    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "C", "fieldbuttons"))
    os.makedirs(out, exist_ok=True)
    fh = open(os.path.join(out, "fieldbuttons.log"), "w", encoding="utf-8")

    def word(addr):
        return struct.unpack("<i", bytes(con.read(addr, 4)))[0]

    def note(tag):
        head = word(word(RESOURCES + 0x36FC))
        kind = con.read(head, 1)[0] if 0x02000000 <= head < 0x02400000 else None
        records = word(RESOURCES + 0x3B3C)
        fh.write(f"f{con.frames} {tag}: queue head type {kind} +4080 {word(RESOURCES + 0x4080)} "
                 f"+4078 {word(RESOURCES + 0x4078)} +407c {word(RESOURCES + 0x407C)} +4074 {word(RESOURCES + 0x4074):#x} "
                 f"records task type {con.read(records, 1)[0]} +24 {con.read(records + 0x24, 1)[0]} +bc {con.read(records + 0xBC, 1)[0]}\n")
        fh.flush()

    def shot(tag):
        Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{tag}.png"))
        note(f"shot {tag}")

    F.run(60)
    shot("start")
    for n in range(12):
        F.hold(0, ["B"], 2)
        note(f"B held {n}")
    F.hold(0, ["B"], 30)
    shot("b_held")
    F.run(30)
    shot("b_released")
    F.hold(0, ["Select"], 4)
    note("select pressed")
    F.run(200)
    shot("select")
    F.hold(0, ["B"], 4)
    F.run(200)
    shot("closed")
    for key, wait in (("X", 60), ("Right", 20), ("Down", 20)):
        F.hold(0, [key], 4)
        F.run(wait)
    shot("menu")
    F.hold(0, ["A"], 4)
    F.run(200)
    shot("menu_records")
    F.hold(0, ["B"], 4)
    F.run(200)
    shot("end")
    fh.close()
