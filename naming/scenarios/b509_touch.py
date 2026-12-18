import os
import struct

import kitpaths

OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b509", "touch"))
START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
OBJECTS = 0x020F33D8 + 8
FIRST, LAST = 0x70, 0x7B
BATTLE = 0x02114E04
SCENE = 0x02391A50


def shot(con, name):
    from PIL import Image
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def dump(con, log):
    hero = u32(con, OBJECTS)
    hx, hy, hz = struct.unpack("<iii", bytes(con.read(hero + 0x44, 12)))
    hface = struct.unpack("<i", bytes(con.read(hero + 0x54, 4)))[0]
    parts = [f"f{con.frames} hero @{hero:#x} ({hx / 4096:.2f}, {hz / 4096:.2f}) rot_y {hface} +c3 {con.read(hero + 0xc3, 1)[0]}"]
    for idx in range(FIRST, LAST + 1):
        obj = u32(con, OBJECTS + idx * 4)
        if not 0x02000000 <= obj < 0x02400000:
            continue
        raw = bytes(con.read(obj, 0x188))
        if struct.unpack_from("<H", raw, 2)[0] == 0xFFFF:
            continue
        x, y, z = struct.unpack_from("<iii", raw, 0x44)
        rot = struct.unpack_from("<i", raw, 0x54)[0]
        state = struct.unpack_from("<i", raw, 0x130)[0]
        data = struct.unpack_from("<I", raw, 0x184)[0]
        size = struct.unpack("<h", bytes(con.read(data + 8, 2)))[0] if 0x02000000 <= data < 0x02400000 else None
        parts.append(f"[{idx:#x}] @{obj:#x} +184 {data:#x} size {size} id {struct.unpack_from('<H', raw, 0x16a)[0]:#x} state {state} motion {raw[0xbe]} "
                     f"flags {raw[0x17d]:#x} ({x / 4096:.2f}, {z / 4096:.2f}) rot_y {rot}")
    log.write(" | ".join(parts) + "\n")
    log.flush()


def play(F):
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as log:
        dump(con, log)
        for i in range(4):
            obj = u32(con, OBJECTS + 4 * i)
            member = u32(con, obj + 0x150)
            log.write(f"f{con.frames} party object {i} {obj:#x} +0x150 {member:#x} +4 {u32(con, member + 4):#010x} low10 {u32(con, member + 4) & 0x3FF} status {u32(con, u32(con, obj + 0x130)):#x}\n")
        party = 0x020F33D8 + 0x2A04
        log.write(f"f{con.frames} party +f78 {list(bytes(con.read(party + 0xF78, 4)))} +f7c {con.read(party + 0xF7C, 1)[0]}\n")
        shot(con, "start")
        for _ in range(120):
            if con.read(BATTLE, 1)[0]:
                break
            F.hold(0, ["Left"], 4)
            dump(con, log)
        log.write(f"f{con.frames} battle byte {con.read(BATTLE, 1)[0]}\n")
        for i in range(36):
            F.run(10)
            battle = u32(con, SCENE + 0x29C)
            side = con.read(battle + 0x8E49, 1)[0] if 0x02000000 <= battle < 0x02400000 else -1
            log.write(f"f{con.frames} pBattle {battle:#x} surpriseSide {side}\n")
            shot(con, f"b{i}")
        log.write(f"f{con.frames} end\n")
