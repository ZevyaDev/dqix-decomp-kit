import os
import struct

import kitpaths

START = {"save": "states/guest.sav", "state": "states/inn.1.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b504", "solo"))
OBJ = 0x02388BAC


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n")

    def watch(tag, frames):
        for _ in range(frames // 10):
            F.run(10)
            b = bytes(con.read(OBJ + 0x484, 0x28))
            flags = struct.unpack("<I", bytes(con.read(OBJ + 0x464, 4)))[0]
            log.write(f"f{con.frames} {tag} screen {b[0x1f]} state {b[0x20]} message {struct.unpack_from('<h', b, 0)[0]} "
                      f"windowId {struct.unpack_from('<h', b, 4)[0]} flags {flags:#x} saved {con.read(OBJ + 0x4BE, 1)[0]}\n")
        log.flush()

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))

    def visit(tag):
        for n in range(16):
            dqix_flows.advance(F, 0, 1, 10)
            watch(f"{tag}{n}", 120)
            shot(f"{tag}{n}")
            if con.read(OBJ + 0x4A4, 1)[0] == 6:
                break

    watch("start", 30)
    dqix_flows.pavo_open(F, 0)
    watch("pavo", 10)
    shot("pavo")
    dqix_flows.menu_pick(F, 0, 0)
    watch("visit", 120)
    shot("visit")
    visit("a")
    watch("wait", 900)
    shot("end")
    dqix_flows.advance(F, 0, 1, 60)
    watch("again", 120)
    shot("again")
    dqix_flows.menu_pick(F, 0, 0)
    watch("visit2", 120)
    visit("b")
    watch("search2", 100)
    shot("search2")
    F.hold(0, ["B"], 3)
    watch("cancel", 300)
    shot("cancelled")
    log.close()
