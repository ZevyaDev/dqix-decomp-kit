import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/rapportal.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M1", "hostinvite"))
WIRELESS = 0x020FEFEC


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "wireless.log"), "w", encoding="utf-8", newline="\n")

    def note(label):
        state = struct.unpack("<i", con.read(WIRELESS, 4))[0]
        info = con.read(WIRELESS + 0x1014, 0x24)
        log.write(f"f{con.frames} {label} state {state} info {info.hex()}\n")
        log.flush()

    def shot(label):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{label}.png"))
        note(label)

    F.run(30)
    shot("start")
    for n in range(4):
        F.hold(0, ["A"], 3)
        F.run(150)
        shot(f"a{n}")
    F.run(240)
    shot("end")
    log.close()
