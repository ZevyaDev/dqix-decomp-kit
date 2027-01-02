import importlib.util
import math
import os
import struct

import dqix_flows

_spec = importlib.util.spec_from_file_location("scout24_prowllib", os.path.join(os.path.dirname(__file__), "scout24_prowllib.py"))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)
B = P.B
_terrain = importlib.util.spec_from_file_location("scout24b_terrain", os.path.join(os.path.dirname(__file__), "scout24b_terrain.py"))
T = importlib.util.module_from_spec(_terrain)
_terrain.loader.exec_module(T)
ZONE = 0x020FB3F0
GAME_STATE = 0x020F33D8
LIMIT = 20000


def where(F):
    player = Mem(F.cons[0]).word(GAME_STATE + 8)
    return tuple(v / 4096 for v in struct.unpack("<3i", bytes(F.cons[0].read(player + 0x44, 12))))


def spot(F):
    x, _, z = where(F)
    return x, z


def zone(F):
    return struct.unpack("<H", bytes(F.cons[0].read(ZONE, 2)))[0]


def monsters(F):
    out = []
    for index in range(0x70, 0x7C):
        obj = P.T.u32(F.cons[0], P.T.OBJECTS + index * 4)
        if not P.T.ptr(obj):
            continue
        raw = bytes(F.cons[0].read(obj, 0x50))
        kind = struct.unpack_from("<H", raw, 2)[0]
        if kind != 0xFFFF:
            x, _, z = struct.unpack_from("<iii", raw, 0x44)
            out.append((kind, x / 4096, z / 4096))
    return out


def quick(F):
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(6):
        F.hold(0, ["A"], 4)
        F.run(200)
    F.run(300)


class Mem:
    def __init__(self, con):
        self.read = lambda a, n: bytes(con.read(a, n))
        self.word = lambda a: struct.unpack("<I", bytes(con.read(a, 4)))[0]


DIRS = [(0, ["Up"]), (45, ["Up", "Right"]), (90, ["Right"]), (135, ["Down", "Right"]), (180, ["Down"]),
        (225, ["Down", "Left"]), (270, ["Left"]), (315, ["Up", "Left"])]


def keys_toward(F, dx, dz):
    mem = Mem(F.cons[0])
    camera = mem.word(GAME_STATE + 0x3B0)
    cx, _, cz = (v / 4096 for v in struct.unpack("<3i", mem.read(camera + 4, 12)))
    x, z = spot(F)
    fx, fz = x - cx, z - cz
    n = math.hypot(fx, fz) or 1
    fx, fz = fx / n, fz / n
    angle = math.degrees(math.atan2(dx * -fz + dz * fx, dx * fx + dz * fz)) % 360
    return min(DIRS, key=lambda d: min(abs(angle - d[0]), 360 - abs(angle - d[0])))[1]


def route(F, grid, tx, tz):
    x, y, z = where(F)
    start = grid.node_at(x, y, z)
    goal = grid.node_at(tx, y, tz)
    if start is None or goal is None:
        return []
    path = grid.astar(start, goal)
    path = path[0] if isinstance(path, tuple) else path
    return grid.waypoints(path) if path else []


def hunt(F, fought, limit=300):
    grid = T.zone_grid(Mem(F.cons[0]))
    last, stuck, turns, points, skipped = spot(F), 0, 0, [], []
    for i in range(limit):
        if P.in_battle(F):
            return True
        x, z = spot(F)
        near = sorted(monsters(F), key=lambda m: (skipped.count(m[0]), fought.count(m[0]), math.hypot(m[1] - x, m[2] - z)))
        if i % 100 == 0:
            print("hunt", i, F.cons[0].frames, zone(F), (round(x, 1), round(z, 1)), [m[0] for m in near], flush=True)
        if near and (i % 60 == 0 or not points):
            points = route(F, grid, near[0][1], near[0][2])
        while points and math.hypot(points[0][0] - x, points[0][1] - z) < 0.35:
            points.pop(0)
        if points:
            keys = keys_toward(F, points[0][0] - x, points[0][1] - z)
        elif near:
            keys = keys_toward(F, near[0][1] - x, near[0][2] - z)
        else:
            keys = [P.SWEEP[(i // 40 + turns) % 4]]
        F.hold(0, keys, 4)
        here = spot(F)
        stuck = stuck + 1 if math.hypot(here[0] - last[0], here[1] - last[1]) < 0.03 else 0
        last = here
        if stuck >= 6:
            stuck, turns, points = 0, turns + 1, []
            if near:
                skipped.append(near[0][0])
            F.hold(0, ["B"], 3)
            F.hold(0, [P.SWEEP[turns % 4]], 30)
    return False


def fight(F, tag, rounds):
    for turn in range(rounds):
        if not P.menu(F):
            return
        if turn == 0:
            P.shot(F, tag)
        P.defend_round(F)
    for _ in range(5):
        if not P.in_battle(F) or not P.menu(F):
            break
        P.flee(F)
    for _ in range(40):
        if not P.in_battle(F):
            break
        F.hold(0, ["A"], 4)
        F.run(60)


def prowl(F, tag, rounds=6, battles=3, fought=None):
    fought = [] if fought is None else fought
    start = F.cons[0].frames
    P.shot(F, f"{tag}_field")
    for number in range(battles):
        before = monsters(F)
        if F.cons[0].frames - start > LIMIT or not hunt(F, fought):
            break
        x, z = spot(F)
        if before or monsters(F):
            fought.append(min(monsters(F) or before, key=lambda m: math.hypot(m[1] - x, m[2] - z))[0])
        fight(F, f"{tag}_b{number}", rounds)
        print(tag, "battle", number, fought, F.cons[0].frames, "still" if P.in_battle(F) else "out", flush=True)
        if P.in_battle(F):
            break
        for _ in range(3):
            F.hold(0, ["B"], 3)
            F.run(60)
        F.run(200)
    P.shot(F, f"{tag}_end")
    return fought


def zoom(F, page, row):
    for name in ["X", "Right", "A", "A", "A"] + ["Right"] * page + ["Down"] * row + ["A"]:
        F.hold(0, [name], 3)
        F.run(60)
    for _ in range(3):
        F.hold(0, ["A"], 3)
        F.run(60)
    F.run(600)


def leave(F, key="Down"):
    town = zone(F)
    for key_now in (key, "Left", "Down", "Right", "Down"):
        for _ in range(30):
            if zone(F) != town or P.in_battle(F):
                F.run(200)
                return
            F.hold(0, [key_now], 20)
            print("leave", key_now, zone(F), [round(v, 1) for v in spot(F)], flush=True) if _ % 10 == 9 else None
