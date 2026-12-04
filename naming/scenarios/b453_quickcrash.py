import os

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b453", "quickcrash"))


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{name}.png"))


def tap(F, key, wait, name=None):
    F.hold(0, [key], 3)
    F.run(wait)
    if name:
        shot(F, name)


def play(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    F.close(0)
    F.run(60)
    tap(F, "X", 60)
    tap(F, "Right", 20)
    tap(F, "Down", 20)
    tap(F, "Down", 20)
    tap(F, "A", 90)
    for _ in range(6):
        tap(F, "Down", 20)
    tap(F, "A", 120, "save_prompt")
    tap(F, "A", 150, "saving")
    F.cons[0].reset()
    F.run(2400)
    tap(F, "Start", 200, "found")
    for i in range(5):
        tap(F, "A", 200, f"a{i}")
