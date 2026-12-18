import math
import os
import struct

import kitpaths

OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b509", "front"))
START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
OBJECTS = 0x020F33D8 + 8
TARGET = 0x71
BATTLE = 0x02114E04
SCENE = 0x02391A50


def shot(con, name):
    from PIL import Image
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def actor(con, idx):
    obj = u32(con, OBJECTS + idx * 4)
    raw = bytes(con.read(obj, 0x188))
    x, y, z, _, ry = struct.unpack_from("<iiiii", raw, 0x44)
    return x / 4096, z / 4096, ry, struct.unpack_from("<i", raw, 0x130)[0]


def play(F):
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as log:
        log.write(f"f{con.frames} hero object {u32(con, OBJECTS):#x} monster object {u32(con, OBJECTS + TARGET * 4):#x}\n")
        phase = 0
        for step in range(400):
            if con.read(BATTLE, 1)[0]:
                break
            hx, hz, hry, _ = actor(con, 0)
            mx, mz, mry, mstate = actor(con, TARGET)
            a = mry / 4096
            fx, fz = math.sin(a), math.cos(a)
            wx, wz = mx + 4.0 * fx + 3.0 * fz, mz + 4.0 * fz - 3.0 * fx
            if phase == 0 and math.hypot(hx - wx, hz - wz) < 0.6:
                phase = 1
            if phase == 1 and math.hypot(hx - (mx + 3.0 * fx), hz - (mz + 3.0 * fz)) < 0.6:
                phase = 2
            if phase == 0:
                gx, gz = wx, wz
            elif phase == 1:
                gx, gz = mx + 3.0 * fx, mz + 3.0 * fz
            else:
                gx, gz = mx, mz
            keys = []
            if abs(hx - gx) > 0.3:
                keys.append("Right" if hx < gx else "Left")
            if abs(hz - gz) > 0.3:
                keys.append("Down" if hz < gz else "Up")
            log.write(f"f{con.frames} phase {phase} hero ({hx:.2f}, {hz:.2f}) rot_y {hry} monster ({mx:.2f}, {mz:.2f}) rot_y {mry} state {mstate} keys {keys}\n")
            if keys:
                F.hold(0, keys, 2)
            else:
                F.run(2)
        log.write(f"f{con.frames} battle byte {con.read(BATTLE, 1)[0]}\n")
        for i in range(36):
            F.run(10)
            battle = u32(con, SCENE + 0x29C)
            side = con.read(battle + 0x8E49, 1)[0] if 0x02000000 <= battle < 0x02400000 else -1
            log.write(f"f{con.frames} pBattle {battle:#x} surpriseSide {side}\n")
            shot(con, f"b{i}")
