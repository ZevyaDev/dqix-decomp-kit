import json
import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b521")
MENU = 0x021D83EC
GAME_STATE = 0x020F33D8


def play(F):
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(OUT, "recipes"))
    os.makedirs(out, exist_ok=True)
    F.run(30)
    F.move_to(0, tz=9.12)
    F.move_to(0, tx=1.74)
    F.align(0, tx=1.74)
    F.move_to(0, tz=7.92)
    F.hold(0, ["Up"], 2)
    F.run(4)
    for n in range(4):
        F.hold(0, ["A"], 3)
        F.run(90)
    F.hold(0, ["Down"], 3)
    F.run(30)
    F.hold(0, ["A"], 3)
    F.run(300)
    m = struct.unpack("<I", bytes(con.read(MENU, 4)))[0]
    lst = m + 0x14C
    head = bytes(con.read(lst, 16))
    prec, cnt = struct.unpack_from("<I", head, 4)[0], struct.unpack_from("<H", head, 10)[0]
    recs = bytes(con.read(prec, cnt * 0x20))
    def u32(a):
        return struct.unpack("<I", bytes(con.read(a, 4)))[0]

    ids_p, cnt_p, n_p = u32(m + 0x48), u32(m + 0x4C), u32(m + 0x50)
    lists = []
    for c in range(9):
        n = struct.unpack("<H", bytes(con.read(n_p + 2 * c, 2)))[0]
        ip, cp = u32(ids_p + 4 * c), u32(cnt_p + 4 * c)
        lists.append([list(struct.unpack(f"<{n}h", bytes(con.read(ip, 2 * n)))), list(bytes(con.read(cp, n)))])
    json.dump({"lists": lists}, open(os.path.join(out, "held.json"), "w"))
    json.dump({"menu": m, "head": head.hex(), "count": cnt, "recipes": recs.hex(),
               "party": bytes(con.read(GAME_STATE + 0x2A04, 0x1000)).hex()}, open(os.path.join(out, "recipes.json"), "w"))
