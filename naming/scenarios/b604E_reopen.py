import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/rapportal.0.mst"}
WIRELESS = 0x020FEFEC
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "E", "reopen"))


def shot(F, log, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))
    state = struct.unpack("<i", con.read(WIRELESS, 4))[0]
    log.write(f"f{con.frames} {tag}: wireless {state}\n")
    log.flush()


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        F.run(30)
        F.hold(0, ["A"], 3)
        F.run(480)
        dqix_flows.advance(F, 0, 4, 90)
        F.close(0)
        shot(F, log, "hosting")
        log.write(f"pavo {dqix_flows.pavo_open(F, 0)}\n")
        dqix_flows.menu_pick(F, 0, 1)
        dqix_flows.advance(F, 0, 3, 120)
        F.close(0)
        shot(F, log, "stopped")
        log.write(f"pavo {dqix_flows.pavo_open(F, 0)}\n")
        shot(F, log, "pavo")
        dqix_flows.menu_pick(F, 0, 1)
        shot(F, log, "invite")
        for n in range(10):
            F.hold(0, ["A"], 3)
            F.run(150)
            shot(F, log, f"a{n}")
