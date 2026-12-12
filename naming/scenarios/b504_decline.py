import os
import struct

import kitpaths

START = {"save": "states/guest.sav", "state": "states/inn.1.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b504", "decline"))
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

    def until(tag, state, key="A", cap=16):
        for n in range(cap):
            if con.read(OBJ + 0x4A4, 1)[0] == state and con.read(OBJ + 0x4A3, 1)[0] == 11:
                return
            dqix_flows.advance(F, 0, 1, 10)
            watch(f"{tag}{n}", 100)
            shot(f"{tag}{n}")

    watch("start", 30)
    dqix_flows.pavo_open(F, 0)
    dqix_flows.menu_pick(F, 0, 0)
    watch("visit", 120)
    until("p1", 1)
    F.hold(0, ["Down"], 3)
    watch("down", 30)
    shot("no1")
    dqix_flows.advance(F, 0, 1, 10)
    watch("no1", 200)
    shot("menu1")
    dqix_flows.advance(F, 0, 1, 10)
    watch("again", 100)
    dqix_flows.menu_pick(F, 0, 0)
    watch("visit2", 120)
    until("q1", 1)
    dqix_flows.advance(F, 0, 1, 10)
    watch("yes1", 100)
    until("q2", 4)
    F.hold(0, ["B"], 3)
    watch("b2", 200)
    shot("b2")
    dqix_flows.advance(F, 0, 1, 10)
    watch("again2", 100)
    dqix_flows.menu_pick(F, 0, 0)
    watch("visit3", 120)
    until("r1", 1)
    F.hold(0, ["B"], 3)
    watch("b1", 200)
    shot("b1")
    log.close()
