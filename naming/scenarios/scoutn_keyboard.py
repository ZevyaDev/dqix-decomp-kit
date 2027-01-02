START = {"save": "saves/dq9ds_kheg_aug30.sav"}


def taps(F, wait, *keys):
    for key in keys:
        F.hold(0, [key], 3)
        F.run(wait)


def touch(F, x, y, wait=90):
    F.cons[0].touch(x, y)
    F.run(6)
    F.cons[0].touch()
    F.run(wait)


def to_title(F):
    F.run(600)
    taps(F, 600, "Start")
    taps(F, 400, "Start")


def delete_log(F):
    taps(F, 30, "Down")
    taps(F, 200, "A")
    taps(F, 30, "Up")
    taps(F, 250, "A")
    taps(F, 30, "Up")
    taps(F, 400, "A")


def to_name(F):
    taps(F, 300, "A", "A")
    taps(F, 400, "A")
    taps(F, 200, "A", "A")
    taps(F, 60, *["A"] * 6)


def play(F):
    to_title(F)
    delete_log(F)
    to_name(F)
    touch(F, 60, 80)
    for x, y in ((36, 104), (36, 120), (36, 144)):
        touch(F, x, y)
        touch(F, 60, 80)
    touch(F, 36, 144)
    for x in (61, 83):
        touch(F, x, 144)
        touch(F, 60, 80)
        touch(F, x, 144)
    touch(F, 140, 144)
    touch(F, 196, 144)
    touch(F, 196, 144)
    taps(F, 90, "Select", "X", "Y", "Start")
    touch(F, 36, 144)
    touch(F, 228, 144, 300)
    taps(F, 200, "A", "B", "B")
