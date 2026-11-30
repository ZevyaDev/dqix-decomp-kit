import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
SPARKLES = 0x02109020
SPOTS = 0x02108FE4
LOG = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M5", "sparkles.log"))


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def dump(F, tag, out):
    con = F.cons[0]
    raw = con.read(SPARKLES, 0x10)
    index = raw[0]
    timer = struct.unpack("<f", raw[4:8])[0]
    model, head = struct.unpack("<II", raw[8:16])
    out.append(f"f{con.frames} {tag} +0={index} +4={timer:.3f} +8={model:#x} +c={head:#x}")
    node, n = head, 0
    while ram(node) and n < 64:
        rec = con.read(node, 0x18)
        ident, x, y, z, anim, nxt = struct.unpack("<iiiiiI", rec)
        out.append(f"  node {node:#x} id={ident} pos=({x}, {y}, {z}) anim={anim} next={nxt:#x}")
        node, n = nxt, n + 1
    spots = con.read(SPOTS, 0x10)
    rec = struct.unpack("<I", spots[4:8])[0]
    k = 0
    while ram(rec) and k < 32:
        body = con.read(rec, 0x70)
        w1 = struct.unpack("<I", body[4:8])[0]
        points = [struct.unpack("<3i", body[0xC + 12 * j:0x18 + 12 * j]) for j in range(8)]
        out.append(f"  spot record {k} {rec:#x} mask={(w1 >> 21) & 0xFF:#04x} points={points[:((w1 >> 17) & 0xF)]}")
        rec = struct.unpack("<I", body[0x6C:0x70])[0]
        k += 1


def snap(F, name, out):
    from PIL import Image
    con = F.cons[0]
    path = f"{LOG}_f{con.frames}_{name}.png"
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(path)
    out.append(f"f{con.frames} shot {os.path.basename(path)}")


def play(F):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    out = []
    dump(F, "start", out)
    F.run(60)
    dump(F, "f60", out)
    snap(F, "field", out)
    with open(LOG, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
