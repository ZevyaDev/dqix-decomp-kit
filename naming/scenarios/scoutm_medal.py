import math

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
ZONE = 0x020FB3F0


def zone(F):
    return int.from_bytes(F.cons[0].read(ZONE, 2), "little")


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def taps(F, wait, *keys):
    for key in keys:
        tap(F, key, wait)


def arrive(F, where):
    if zone(F) != where:
        raise RuntimeError(f"zone {zone(F)} at {F.pos(0)}, expected {where}")


def camera_yaw(F):
    for key, offset in (("Right", 0), ("Down", math.pi / 2), ("Left", math.pi), ("Up", -math.pi / 2)):
        x, z = F.pos(0)
        F.hold(0, [key], 6)
        nx, nz = F.pos(0)
        if math.hypot(nx - x, nz - z) > 0.3:
            return math.atan2(nz - z, nx - x) - offset
    return 0.0


def walk_turned_camera(F, tx, tz):
    for _ in range(4):
        yaw, stuck = camera_yaw(F), 0
        for _ in range(200):
            x, z = F.pos(0)
            if math.hypot(tx - x, tz - z) <= 0.35:
                return
            angle = math.atan2(tz - z, tx - x) - yaw
            c, s = math.cos(angle), math.sin(angle)
            keys = [("Right" if c > 0 else "Left")] if abs(c) > 0.38 else []
            keys += [("Down" if s > 0 else "Up")] if abs(s) > 0.38 else []
            F.hold(0, keys, 3)
            if zone(F) != 20009:
                return
            nx, nz = F.pos(0)
            stuck = stuck + 1 if abs(nx - x) + abs(nz - z) < 0.02 else 0
            if stuck > 4:
                break


def zoom_to_dourbridge(F):
    F.run(2)
    tap(F, "X", 60)
    tap(F, "Right", 30)
    taps(F, 90, "A", "A", "A")
    tap(F, "Right", 40)
    tap(F, "Down", 30)
    tap(F, "A", 90)
    tap(F, "A", 600)
    arrive(F, 20009)
    walk_turned_camera(F, 4, 27)
    F.run(300)
    arrive(F, 1800)


def walk_to_captain(F):
    F.move_to(0, tx=-24, tz=27.8)
    F.hold(0, ["Up"], 150)
    F.move_to(0, tx=-26.5)
    F.hold(0, ["Up"], 150)
    F.hold(0, ["Up", "Right"], 100)
    F.move_to(0, tz=-8)
    F.hold(0, ["Right"], 200)
    F.hold(0, ["Right"], 150)
    F.hold(0, ["Right"], 150)
    F.move_to(0, tx=24.4)
    F.move_to(0, tz=-7.75)
    F.move_to(0, tz=-12.5)
    F.move_to(0, tx=19.45)
    F.hold(0, ["Up"], 90)
    F.run(200)
    arrive(F, 1807)
    F.hold(0, ["Up"], 200)
    tap(F, "A", 100)


def trade_medals(F):
    for key in ("Left", "Down"):
        F.hold(0, [key], 3)
        F.run(6)
        tap(F, "A", 120)
    taps(F, 150, *["A"] * 4)
    taps(F, 150, *["A"] * 4)
    tap(F, "A", 150)
    taps(F, 20, *["Down"] * 5)
    taps(F, 150, "A", "B")
    tap(F, "A", 200)
    taps(F, 150, *["A"] * 4)
    taps(F, 150, "A", "A", "A")
    taps(F, 20, *["Down"] * 5)
    taps(F, 150, "A", "A", "A")
    taps(F, 150, "B", "A", "B", "B", "A", "A")
    taps(F, 150, *["B"] * 6)


def play(F):
    zoom_to_dourbridge(F)
    walk_to_captain(F)
    trade_medals(F)
