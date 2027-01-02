START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def taps(F, wait, *keys):
    for key in keys:
        F.hold(0, [key], 3)
        F.run(wait)


def play(F):
    F.run(30)
    taps(F, 60, "X")
    taps(F, 20, "Right", "Down")
    taps(F, 350, "A")
    taps(F, 60, *["Down"] * 6)
    taps(F, 200, "A")
    taps(F, 90, "L", "R", "L")
    taps(F, 100, "A", "Down", "A")
    taps(F, 150, "A")
    taps(F, 90, "B")
    taps(F, 100, "A")
    taps(F, 150, "A", "A", "A")
    taps(F, 90, "B")
    taps(F, 100, "A")
    taps(F, 150, "A", "A", "A", "A")
    taps(F, 100, "A")
    taps(F, 90, "L", "R")
    taps(F, 150, "B")
    taps(F, 30, "Up")
    taps(F, 250, "A")
    taps(F, 150, "A", "A")
    taps(F, 200, "B", "B", "B", "B")
