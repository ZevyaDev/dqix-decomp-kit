import os
import struct

import kitpaths

START = {"save": "saves/story/079 - Goresby-Purrvis defeated again.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b618", "O", "shaft"))
ZONE3D = 0x020FB3F0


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
        pos = tuple(round(v, 3) for v in F.pos3(0))
        fh.write(f"f{con.frames} {what} zone {zone} pos {pos}\n")
        fh.flush()
        return zone, pos

    def go(fh, name, key, stop, limit=60):
        last = None
        still = 0
        for k in range(limit):
            F.hold(0, [key], 6)
            zone, pos = line(fh, f"{name}{k}")
            still = still + 1 if pos == last else 0
            last = pos
            if stop(pos) or still > 8 or zone != 4421:
                break
        shot(con, name)

    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        dqix_flows.boot_all(F)
        F.run(300)
        for k in range(4):
            F.hold(0, ["A"], 4)
            F.run(200)
        F.run(300)
        line(fh, "field")
        for k in range(60):
            F.hold(0, ["Down"], 6)
            if line(fh, f"fall{k}")[0] == 4421:
                break
        F.run(400)
        line(fh, "arrived")
        go(fh, "north", "Up", lambda p: p[2] < 9.4)
        go(fh, "east", "Right", lambda p: p[0] > -0.2)
        go(fh, "pit", "Down", lambda p: p[1] < 7.0)
        for k in range(300):
            F.run(4)
            zone, pos = line(fh, f"wait{k}")
            if k % 20 == 5:
                shot(con, f"wait{k}")
