import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/rapportal.0.mst"}
WIRELESS = 0x020FEFEC
LINK = 0x021015A0
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M7", "hostclose"))


def note(F, log, tag):
    con = F.cons[0]
    state = struct.unpack("<i", con.read(WIRELESS, 4))[0]
    link = struct.unpack("<i", con.read(LINK + 0x10, 4))[0]
    info = con.read(WIRELESS + 0x1014, 0x24).hex(" ")
    log.write(f"f{con.frames} {tag}: wireless {state} link {link} info {info}\n")
    log.flush()


def shot(F, log, tag):
    from PIL import Image
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{F.cons[0].frames:05d}_{tag}.png"))
    note(F, log, tag)


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "hostclose.log"), "w", encoding="utf-8", newline="\n") as log:
        F.run(30)
        shot(F, log, "start")
        F.hold(0, ["A"], 3)
        F.run(480)
        for n in range(4):
            F.hold(0, ["A"], 3)
            F.run(90)
        F.close(0)
        shot(F, log, "closed")
        log.write(f"pavo {dqix_flows.pavo_open(F, 0)}\n")
        shot(F, log, "pavo")
        dqix_flows.menu_pick(F, 0, 1)
        shot(F, log, "stop")
        for n in range(8):
            F.hold(0, ["A"], 3)
            for k in range(4):
                F.run(30)
                note(F, log, f"stop{n}.{k}")
            shot(F, log, f"stop{n}")
