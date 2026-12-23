import os
import struct

import kitpaths

START = {"save": "states/guest.sav", "state": "states/found_world.1.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b504", "yes"))
OBJ = 0x02388BAC
WINDOW = 0x0210781C


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n")
    seen = [None]

    def note(tag):
        b = bytes(con.read(OBJ + 0x484, 0x28))
        flags = struct.unpack("<I", bytes(con.read(OBJ + 0x464, 4)))[0]
        window = struct.unpack("<I", bytes(con.read(WINDOW, 4)))[0]
        marker = con.read(window + 0x19CA, 1)[0]
        count = struct.unpack("<h", bytes(con.read(OBJ + 0x226, 2)))[0]
        entries = bytes(con.read(OBJ, 0x37 * 2))
        log.write(f"f{con.frames} {tag} screen {b[0x1f]} state {b[0x20]} message {struct.unpack_from('<h', b, 0)[0]} "
                  f"windowId {struct.unpack_from('<h', b, 4)[0]} selected {struct.unpack_from('<h', b, 0x14)[0]} "
                  f"count {count} flags {flags:#x} marker {marker} entry0 {entries[:2].hex()} {entries[0x31:0x37].hex()}\n")
        now = (b[0x1f], b[0x20])
        if now != seen[0]:
            seen[0] = now
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames:05d}_{tag}_s{b[0x20]}.png"))

    def watch(tag, frames):
        for _ in range(frames // 10):
            F.run(10)
            note(tag)
        log.flush()

    watch("start", 60)
    for key, tag, frames in (("A", "select", 120), ("A", "yes", 900)):
        con.set_keys([key])
        F.run(4)
        con.set_keys([])
        watch(tag, frames)
    log.close()
