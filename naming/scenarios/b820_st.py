START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    F.run(30)
    for key, wait in (("X", 60), ("Right", 20), ("A", 90), ("A", 120), ("Right", 40), ("Down", 25), ("Down", 25),
                      ("Down", 25), ("A", 90)):
        tap(F, key, wait)
    for _ in range(6):
        tap(F, "A", 60)
    for _ in range(4):
        tap(F, "B", 40)
    F.run(120)
