import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M1", "search"))
WIRELESS = 0x020FEFEC


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "wireless.log"), "w", encoding="utf-8", newline="\n")
    last = [None]

    def note(label, always=False):
        state = struct.unpack("<i", con.read(WIRELESS, 4))[0]
        found = struct.unpack("<i", con.read(WIRELESS + 0xC, 4))[0]
        info = con.read(WIRELESS + 0x1014, 0x24).hex()
        now = (state, found, info)
        if always or now != last[0]:
            log.write(f"f{con.frames} {label} state {state} found {found} info {info}\n")
            log.flush()
            last[0] = now

    def shot(label):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{label}.png"))
        note(label, True)

    def watch(label, frames):
        for _ in range(frames // 10):
            F.run(10)
            note(label)

    shot("start")
    dqix_flows.pavo_open(F, 0)
    for n in range(9):
        F.hold(0, ["A"], 3)
        watch(f"a{n}", 150)
    for n in range(2):
        F.hold(0, ["B"], 3)
        watch(f"b{n}", 150)
    shot("searching")
    F.hold(0, ["B"], 3)
    watch("cancel", 150)
    shot("end")
    log.close()
