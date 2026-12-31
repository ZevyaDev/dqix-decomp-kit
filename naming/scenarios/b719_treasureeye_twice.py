START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    def press(key, wait):
        F.hold(0, [key], 3)
        F.run(wait)

    def cast():
        press("X", 60)
        press("Right", 20)
        press("A", 90)
        press("A", 120)
        press("Right", 40)
        press("Down", 25)
        press("Down", 25)
        press("A", 120)
        for _ in range(4):
            press("A", 90)
        F.close(0)
        F.run(120)

    F.run(30)
    cast()
    cast()
