import os
import struct

import kitpaths

START = {"save": "saves/story/079 - Goresby-Purrvis defeated again.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b618", "O", "mighty"))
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

    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        dqix_flows.boot_all(F)
        F.run(300)
        for k in range(4):
            F.hold(0, ["A"], 4)
            F.run(200)
            line(fh, f"load{k}")
        F.run(300)
        line(fh, "field")
        shot(con, "field")
        last = None
        for k in range(120):
            F.hold(0, ["Up"], 6)
            now = line(fh, f"up{k}")
            if k % 15 == 14:
                shot(con, f"up{k}")
            if now == last and k > 30:
                break
            last = now
        shot(con, "end")
        for k in range(100):
            F.run(6)
            line(fh, f"wait{k}")
            if k in (5, 15, 30, 60, 99):
                shot(con, f"wait{k}")
        for k in range(120):
            F.hold(0, ["Down"], 6)
            line(fh, f"down{k}")
            if k % 15 == 14:
                shot(con, f"down{k}")
