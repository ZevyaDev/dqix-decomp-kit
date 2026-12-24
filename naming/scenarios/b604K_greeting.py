import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "K", "greeting"))
MENU = 0x02388BAC


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def tap(key, wait, name):
            F.hold(0, [key], 3)
            F.run(wait)
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))
            step, window = con.read(MENU + 0x1370, 2)
            log.write(f"f{con.frames} {name} key {key} step {step} window {window}\n")
            log.flush()

        F.run(30)
        tap("X", 40, "menu")
        tap("Right", 15, "right")
        tap("Down", 15, "down0")
        tap("Down", 15, "down1")
        tap("A", 90, "misc")
        for n in range(4):
            tap("Down", 20, f"misc_down{n}")
        tap("A", 150, "profile")
        for n in range(5):
            tap("Down", 25, f"profile_down{n}")
        tap("A", 120, "greeting")
        tap("Right", 20, "key_right0")
        tap("A", 30, "key_typed")
        tap("Right", 20, "key_right1")
        tap("Down", 20, "key_down")
        tap("L", 30, "key_l")
        tap("Select", 40, "page")
        tap("B", 40, "key_b")
