import os
import kitpaths
START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names/b391/M3/questcancel"))


def press(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"{name}.png"))

    F.run(30)
    press(F, "X", 60)
    press(F, "Right", 20)
    press(F, "Down", 20)
    press(F, "A", 200)
    for _ in range(5):
        press(F, "Down", 30)
    press(F, "A", 200)
    press(F, "A", 150)
    shot("1_list")
    press(F, "A", 120)
    shot("2_prompt")
    press(F, "Up", 30)
    shot("3_yes")
    press(F, "A", 150)
    shot("4_sure")
    press(F, "Up", 30)
    press(F, "A", 150)
    shot("5_after")
    press(F, "A", 150)
    shot("6_list")
    for _ in range(5):
        press(F, "B", 60)
