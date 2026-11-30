import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M3", "glyphs"))
WINDOW = 0x021152F4


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "glyphs.log"), "w", encoding="utf-8")
    con = F.cons[0]
    last = [None]

    def note():
        used = struct.unpack("<i", con.read(WINDOW + 0x9B4, 4))[0]
        count, start = struct.unpack("<I", con.read(WINDOW + 0x6C, 4))[0], struct.unpack("<I", con.read(WINDOW + 0x88, 4))[0]
        uses = con.read(WINDOW + 0x17B8, 0x80)
        row = (used, count, start, sum(uses), sum(1 for u in uses if u))
        if row != last[0]:
            log.write(f"f{con.frames} +0x9b4 {used} +0x6c {count} +0x88 {start} use-count sum {row[3]} "
                      f"slots in use {row[4]}\n")
            log.flush()
            last[0] = row

    plain = F.run

    def run(frames):
        while frames > 0:
            step = min(frames, 2)
            plain(step)
            frames -= step
            note()

    F.run = run
    dqix_flows.boot_all(F)
    dqix_flows.leave_church(F, 0)
    F.run(60)
    log.close()
