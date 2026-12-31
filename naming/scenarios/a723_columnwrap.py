"""Batch 723, KeyMenuCursor hasColumnWrap_3c_: Left and Right in the field menu and in the Equip member choice. Buttons only, no game memory written."""
START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def press(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def sides(F):
    for key in ("Right", "Right", "Left", "Left", "Left", "Right"):
        press(F, key, 14)


def play(F):
    F.run(30)
    press(F, "X", 40)
    sides(F)
    press(F, "Down", 15)
    press(F, "A", 90)
    press(F, "A", 90)
    sides(F)
    for _ in range(4):
        press(F, "B", 40)
