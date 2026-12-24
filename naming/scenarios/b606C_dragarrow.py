import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b606", "C", "dragarrow"))
RESOURCES = 0x020F33D8


def play(F):
    from PIL import Image

    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]

    def u32(address):
        return struct.unpack("<I", bytes(con.read(address, 4)))[0]

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))

    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def note(what):
            arrows = u32(u32(RESOURCES) + 0x4328)
            raw = bytes(con.read(arrows + 0x220, 0x11))
            direction = struct.unpack("<4h", raw[8:16])
            log.write(f"f{con.frames} {what} start={raw[0]},{raw[1]} touch={raw[2]},{raw[3]} "
                      f"active={raw[4]} held={raw[5]} released={raw[6]} direction={direction[:3]} angle={direction[3]}\n")
            log.flush()

        F.run(60)
        note("before")
        for name, x, y in (("still", 128, 100), ("up", 128, 60), ("right", 176, 100), ("down", 128, 150), ("left", 80, 100)):
            for _ in range(12):
                con.touch(128, 100)
                F.run(1)
            note(f"{name} pressed")
            for _ in range(20):
                con.touch(x, y)
                F.run(1)
            note(f"{name} dragged")
            shot(name)
            con.touch()
            F.run(20)
            note(f"{name} lifted")
