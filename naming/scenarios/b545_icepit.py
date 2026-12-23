START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/grotto.mst"}
REGULAR = (40001, 41100)


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def zone(F):
    return int.from_bytes(F.cons[0].read(0x020FB3F0, 2), "little")


def play(F):
    F.run(30)
    tap(F, "X", 60)
    tap(F, "A", 120)
    tap(F, "Down", 30)
    tap(F, "Down", 30)
    tap(F, "A", 200)
    for _ in range(3):
        tap(F, "Right", 60)
    for _ in range(5):
        tap(F, "Down", 20)
    tap(F, "A", 90)
    tap(F, "A", 120)
    for _ in range(6):
        tap(F, "B", 60)
    F.run(60)
    F.hold(0, ["Up"], 40)
    F.hold(0, ["A"], 4)
    for _ in range(60):
        if REGULAR[0] <= zone(F) <= REGULAR[1]:
            break
        F.run(10)
    F.run(200)
    for key, frames in (("Down", 60), ("Left", 90), ("Down", 90), ("Right", 120), ("Down", 90), ("Left", 120)):
        F.hold(0, [key], frames)
