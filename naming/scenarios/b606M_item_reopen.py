START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    F.run(30)
    tap(F, "X", 90)
    tap(F, "A", 90)
    tap(F, "Down", 30)
    tap(F, "A", 90)
    tap(F, "B", 5)
    tap(F, "A", 90)
    tap(F, "B", 90)
    tap(F, "Up", 30)
    tap(F, "A", 90)
    tap(F, "A", 90)
    tap(F, "B", 5)
    tap(F, "Down", 3)
    tap(F, "A", 120)
