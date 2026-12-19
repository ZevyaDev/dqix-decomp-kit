import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
BATTLE = 0x02114E04
OBJECTS = 0x020F33E0
LEADER = 0x020F3784
RESOURCES = 0x021D82E4
LOG = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b524", "pickup_watch.log"))


def hero(con):
    index, = struct.unpack("<I", bytes(con.read(LEADER, 4)))
    obj, = struct.unpack("<I", bytes(con.read(OBJECTS + 4 * index, 4)))
    x, z = struct.unpack("<ii", bytes(con.read(obj + 0x44, 4)) + bytes(con.read(obj + 0x4C, 4)))
    return x / 4096, z / 4096


def task(con):
    base, = struct.unpack("<I", bytes(con.read(RESOURCES, 4)))
    ptr, = struct.unpack("<I", bytes(con.read(base + 0x3B28, 4)))
    return ptr


def play(F):
    con = F.cons[0]
    for _ in range(60):
        if con.read(BATTLE, 1)[0]:
            for _ in range(80):
                F.hold(0, ["A"], 3)
                F.run(27)
                if not con.read(BATTLE, 1)[0]:
                    break
            F.run(120)
        hx, hz = hero(con)
        cx, cz = F.pos(0)
        if abs(hx - 3.0) < 3 and abs(hz - 29.0) < 3:
            break
        F.move_to(0, tx=3.0 + cx - hx, tz=29.0 + cz - hz, tol=1.0, max_steps=10)
    hx, hz = hero(con)
    cx, cz = F.pos(0)
    F.align(0, tx=3.0 + cx - hx)
    hx, hz = hero(con)
    cx, cz = F.pos(0)
    F.align(0, tz=29.0 + cz - hz)
    F.run(30)
    F.hold(0, ["A"], 3)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    out = []
    last = None
    for _ in range(500):
        F.run(1)
        t = task(con)
        raw = bytes(con.read(t, 0x30))
        kind, done, step, guest = raw[0], raw[1], raw[8], raw[9]
        timer, item = struct.unpack("<Hh", raw[10:14])
        angle, fade, sprite = struct.unpack("<iiI", raw[0x20:0x2C])
        alpha = struct.unpack("<h", bytes(con.read(sprite + 0x82, 2)))[0] if 0x02000000 <= sprite < 0x02400000 else None
        row = (kind, done, step, guest, timer, item, angle, fade, alpha)
        if row != last:
            out.append(f"f{con.frames} type={kind} done={done} step={step} +9={guest} timer={timer} item={item:#x} angle={angle} fade={fade} sprite={sprite:#x} alpha={alpha}")
            last = row
    with open(LOG, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
