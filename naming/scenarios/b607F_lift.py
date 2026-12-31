import os
import struct

import kitpaths

START = {"save": "saves/story/079 - Goresby-Purrvis defeated again.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b607", "F", "lift"))
ZONE3D = 0x020FB3F0
OBJECT = 0x0210A134 - 0x44


def shot(con, name):
    from PIL import Image
    image = Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1)
    image.convert("RGB").save(os.path.join(OUT, name + ".png"))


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
        return zone, pos

    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        dqix_flows.boot_all(F)
        F.run(300)
        for k in range(6):
            F.hold(0, ["A"], 4)
            F.run(200)
            line(fh, f"load{k}")
        F.run(300)
        start = line(fh, "field")[0]
        for k in range(60):
            F.hold(0, ["Down"], 6)
            if line(fh, f"down{k}")[0] != start:
                break
        F.run(400)
        line(fh, "arrived")
        shot(con, "arrived")
        for k in range(80):
            F.hold(0, ["Up"], 6)
            zone, pos = line(fh, f"up{k}")
            if pos[2] < 4.0:
                break
        shot(con, "stepped")
        for k in range(200):
            F.run(4)
            line(fh, f"wait{k}")
            if k in (10, 30, 50, 70, 90):
                shot(con, f"wait{k}")
