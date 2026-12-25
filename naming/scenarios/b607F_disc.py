import os
import struct

import kitpaths

START = {"save": "saves/story/079 - Goresby-Purrvis defeated again.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b607", "F", "disc"))
ZONE3D = 0x020FB3F0
OBJECT = 0x0210A134 - 0x44


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]

    def line(fh, what):
        zone = struct.unpack("<H", con.read(ZONE3D, 2))[0]
        yaw = struct.unpack("<i", con.read(OBJECT + 0x54, 4))[0]
        fall, facing = struct.unpack("<hh", con.read(OBJECT + 0xAC, 4))
        pos = tuple(round(v, 3) for v in F.pos3(0))
        fh.write(f"f{con.frames} {what} zone {zone} pos {pos} yaw {yaw} +ac {fall} +ae {facing}\n")
        fh.flush()
        return zone

    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        dqix_flows.boot_all(F)
        F.run(300)
        for k in range(6):
            F.hold(0, ["A"], 4)
            F.run(200)
            line(fh, f"load{k}")
        F.run(300)
        start = line(fh, "field")
        for k in range(60):
            F.hold(0, ["Down"], 6)
            if line(fh, f"down{k}") != start:
                break
        for k in range(300):
            F.run(4)
            line(fh, f"wait{k}")
