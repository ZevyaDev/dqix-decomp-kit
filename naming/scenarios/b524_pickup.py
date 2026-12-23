import struct

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
BATTLE = 0x02114E04
OBJECTS = 0x020F33E0
LEADER = 0x020F3784


def hero(con):
    index, = struct.unpack("<I", bytes(con.read(LEADER, 4)))
    obj, = struct.unpack("<I", bytes(con.read(OBJECTS + 4 * index, 4)))
    x, z = struct.unpack("<ii", bytes(con.read(obj + 0x44, 4)) + bytes(con.read(obj + 0x4C, 4)))
    return x / 4096, z / 4096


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
    F.run(500)
