import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
GLOBAL = 0x021707C4


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "O5", "itemlist"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "itemlist.log"), "w", encoding="utf-8", newline="\n")

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{tag}.png"))

    def dump(tag):
        ptr = struct.unpack("<I", con.read(GLOBAL, 4))[0]
        text = f"f{con.frames} {tag}: data_ov004_021707c4 = {ptr:#010x}"
        if 0x02000000 <= ptr < 0x02400000:
            raw = con.read(ptr, 0x12)
            entries = [struct.unpack("<hhBB", raw[i * 6:i * 6 + 6]) for i in range(2)]
            total, found = struct.unpack("<hh", raw[0xC:0x10])
            text += f" entries {entries} +0xc {total} +0xe {found} +0x10 {raw[0x10]}"
        log.write(text + "\n")
        log.flush()

    def press(key, wait, tag=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if tag:
            dump(tag)
            shot(tag)

    F.run(30)
    dump("field")
    press("X", 60)
    press("Right", 20)
    press("Down", 20)
    press("A", 200, "records")
    press("Down", 30)
    press("Down", 30, "cursor")
    press("A", 200, "opened")
    press("A", 120, "first")
    press("Right", 60, "right")
    press("B", 120, "back")
    press("B", 120, "back2")
    press("B", 60)
    press("B", 60)
    log.close()
