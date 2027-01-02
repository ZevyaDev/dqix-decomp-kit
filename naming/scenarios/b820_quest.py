import os

import kitpaths

START = {"save": "saves/story/011 - Arrival in Stornway.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b820", "quest"))


def shot(F, tag):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))
    print(f"f{con.frames} {tag} at {tuple(round(v, 2) for v in F.pos3(0))}", flush=True)


def play(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(4):
        F.hold(0, ["A"], 3)
        F.run(60)
    F.close(0)
    F.move_to(0, tz=9)
    F.move_to(0, tx=-0.6)
    F.walk(0, ["Down"])
    F.hold(0, ["A"], 3)
    F.run(100)
    shot(F, "talk")
    for page in range(6):
        F.hold(0, ["A"], 3)
        F.run(100)
        shot(F, f"page{page}")
