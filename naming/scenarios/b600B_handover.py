import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("b600B_dourbridge",
                                               os.path.join(os.path.dirname(__file__), "b600B_dourbridge.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)

START = {"save": "saves/dq9ds_kheg_aug30.sav",
         "state": os.path.join(D.L.kitpaths.SP, "names", "b600", "B", "run", "dourbridge", "dourbridge.mst")}
TOWN = 1800
GAME_STATE = 0x020F33D8
TALK_TASK = 5
ROUTE = ((-25.5, 27.2), (-26.0, 20.0), (-26.1, 6.2), (-17.75, 6.0), (-15.5, 6.2), (-14.3, 7.8),
         (-13.0, 13.0), (-11.5, 19.0), (-10.0, 21.5), (-10.4, 25.5))
SIDES = ((0.0, -1.1, "Down"), (1.1, 0.0, "Left"), (0.0, 1.1, "Up"), (-1.1, 0.0, "Right"))


def walk(R, keys, frames):
    R.F.hold(0, keys, frames)
    return R.zone() == TOWN


def camera(R):
    return D.pos(R)


def hero(R):
    leader = R.u32(GAME_STATE + 8 + R.u32(GAME_STATE + 0x3AC) * 4)
    return tuple(v / 4096 for v in struct.unpack("<3i", bytes(R.con.read(leader + 0x44, 12))))


def goto(R, tx, tz, where=camera, tol=0.5, steps=120):
    best, since = 1e9, 0
    for _ in range(steps):
        x, _, z = where(R)
        keys = ["Right" if x < tx else "Left"] if abs(x - tx) > tol else []
        keys += ["Down" if z < tz else "Up"] if abs(z - tz) > tol else []
        if not keys:
            return True
        gap = abs(x - tx) + abs(z - tz)
        best, since = (gap, 0) if gap < best - 0.1 else (best, since + 1)
        if since > 8:
            return False
        R.F.hold(0, keys, 4)
    return False


def meet(R, x, z):
    for dx, dz, key in SIDES:
        R.note(f"side {key} reached {goto(R, x + dx, z + dz, hero, 0.25)} hero {hero(R)}")
        R.F.hold(0, [key], 5)
        R.F.run(15)
        R.shot("side" + key)
        R.F.hold(0, ["A"], 3)
        R.F.run(20)
        if TALK_TASK in R.tasks():
            return True
    return False


def play(F):
    R = D.L.Run(F, "handover")
    F.run(10)
    for _ in range(24):
        if walk(R, ["Right"], 16) or walk(R, ["Up"], 8):
            break
    F.run(400)
    x, z = [(row[1], row[3]) for row in D.npcs(R) if row[0] == D.COLLECTOR][0]
    for i, (tx, tz) in enumerate(ROUTE):
        R.note(f"way {i} {goto(R, tx, tz)} camera {camera(R)} hero {hero(R)}")
    for tx in (-9.0, -8.0, -7.0, -6.0, -5.0, -4.0, -11.5, -12.5):
        goto(R, tx, 13.5, hero, 0.25)
        passed = goto(R, tx, 18.0, hero, 0.25)
        R.note(f"under the bridge at {tx}: {passed} hero {hero(R)}")
        R.shot("under")
        if hero(R)[2] > 16.5:
            break
    for tx, tz in ((-10.5, 18.5), (-12.0, 22.0), (-10.5, 25.4), (-4.5, 22.0), (-5.0, 27.0), (-9.4, 26.66)):
        R.note(f"quay {(tx, tz)} {goto(R, tx, tz, hero, 0.3)} hero {hero(R)}")
        R.shot("quay")
        if abs(hero(R)[0] - x) + abs(hero(R)[2] - z) < 1.8:
            break
    R.note(f"npc 23 at {x:.2f}, {z:.2f}: met {meet(R, x, z)}")
    for i in range(20):
        R.trace(90, ["A"], f"talk{i}")
        R.note(f"quest 38 {D.quest(R, 38)}")
