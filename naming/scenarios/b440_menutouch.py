import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
TOUCH_GROUPS = (0x0238CD5C, 0x0238DD64)
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names/b440/menutouch"))


def press(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "menutouch.log"), "w")
    last = [None]

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"{name}.png"))
        log.write(f"f{con.frames} shot {name}.png\n")

    def watch(n):
        for _ in range(n):
            F.run(1)
            g = " / ".join(con.read(a, 3 * 0x16).hex() for a in TOUCH_GROUPS)
            if g != last[0]:
                log.write(f"f{con.frames} touch groups {g}\n")
                last[0] = g
        log.flush()

    def tap(x, y, wait):
        log.write(f"f{con.frames} touch ({x}, {y})\n")
        con.touch(x, y)
        watch(4)
        con.touch()
        log.write(f"f{con.frames} release\n")
        watch(wait)

    F.run(30)
    press(F, "X", 60)
    press(F, "Right", 20)
    press(F, "Down", 20)
    press(F, "A", 200)
    for _ in range(5):
        press(F, "Down", 30)
    press(F, "A", 0)
    watch(200)
    shot("1_chooser")
    tap(128, 170, 150)
    shot("2_records")
    press(F, "A", 0)
    watch(200)
    shot("3_chooser")
    tap(128, 88, 60)
    shot("4_touched")
    press(F, "A", 0)
    watch(200)
    shot("5_list")
    tap(212, 28, 150)
    shot("6_sorted")
    tap(60, 20, 150)
    shot("7_outside")
    for _ in range(6):
        press(F, "B", 0)
        watch(60)
    log.close()
