START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def touch(F, x, y, wait):
    F.cons[0].touch(x, y)
    F.run(4)
    F.cons[0].touch()
    F.run(wait)


def pick_wing(F, extra=0):
    tap(F, "X", 60)
    tap(F, "A", 60)
    tap(F, "A", 60)
    tap(F, "Down", 30)
    for _ in range(3 + extra):
        tap(F, "Down", 40)
    tap(F, "A", 90)
    tap(F, "Right", 60)
    tap(F, "Down", 30)
    tap(F, "Down", 30)
    tap(F, "A", 90)
    tap(F, "A", 90)


def browse(F):
    tap(F, "Down", 30)
    tap(F, "Right", 40)
    tap(F, "Right", 40)
    tap(F, "Left", 40)
    touch(F, 250, 114, 40)
    touch(F, 143, 114, 40)


def play(F):
    F.run(10)
    pick_wing(F)
    browse(F)
    tap(F, "B", 90)
    tap(F, "A", 90)
    tap(F, "A", 90)
    tap(F, "A", 90)
    for _ in range(3):
        tap(F, "A", 60)
    F.run(600)
    tap(F, "X", 60)
    tap(F, "Right", 20)
    tap(F, "A", 90)
    tap(F, "A", 120)
    tap(F, "A", 150)
    browse(F)
    tap(F, "B", 90)
    tap(F, "A", 150)
    touch(F, 180, 36, 60)
    touch(F, 180, 36, 90)
    for _ in range(3):
        tap(F, "A", 60)
    F.run(600)
