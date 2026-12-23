import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b477", "scanqr")) + ".log"
MANAGER = 0x021075F4
ZONE = 0x020FB3F0


def play(F):
    con = F.cons[0]
    F.run(30)

    def u32(a):
        return struct.unpack("<I", bytes(con.read(a, 4)))[0]

    def s32(a):
        return struct.unpack("<i", bytes(con.read(a, 4)))[0]

    def text(a, n=12):
        return bytes(con.read(a, n)).split(b"\0")[0]

    with open(OUT, "w") as fh:
        cur = u32(ZONE + 8)
        fh.write(f"f{con.frames} zone {struct.unpack('<H', bytes(con.read(ZONE, 2)))[0]} map {text(cur + 5, 8)} hero {F.pos(0)}\n")
        for i in range(0x20):
            npc = u32(MANAGER + 0xC + 4 * i)
            if not (0x02000000 <= npc < 0x02400000):
                continue
            data = u32(npc + 8)
            place = u32(npc + 0xC)
            spr = u32(npc + 0x14)
            sp = tuple(round(s32(spr + 4 + 4 * k) / 4096, 2) for k in range(3)) if 0x02000000 <= spr < 0x02400000 else None
            pl = tuple(round(s32(place + 0x10 + 4 * k) / 4096, 2) for k in range(3)) if 0x02000000 <= place < 0x02400000 else None
            fh.write(f"  slot {i} npc {npc:x} data {data:x} sprite_ptr {spr:x} flags {u32(npc):x} id {struct.unpack('<H', bytes(con.read(data, 2)))[0]:#x} b2 {con.read(data + 2, 1)[0]} b3 {con.read(data + 3, 1)[0]} name {text(data + 4)} place {pl} sprite {sp}\n")
