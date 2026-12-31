import os

import kitpaths

SP = kitpaths.SP
BLANK = os.path.join(SP, "names", "b613", "L", "blank.sav")
OUT = kitpaths.fresh(os.path.join(SP, "names", "b613", "L", "keyarrows"))

if not os.path.exists(BLANK):
    with open(BLANK, "wb") as f:
        f.write(b"\xff" * 0x80000)

START = {"save": BLANK}
KEYBOARD_FRAME = 4640


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))

    T = dqix_flows.T
    F.run(T["power_on_to_title"])
    F.hold(0, ["Start"], 4)
    F.run(T["title_start_to_log_list"] + 200)
    for n in range(4):
        F.hold(0, ["A"], 4)
        F.run(150)
    F.hold(0, ["A"], 4)
    F.run(300)
    while con.frames < KEYBOARD_FRAME:
        F.hold(0, ["A"], 4)
        F.run(160)
    F.run(200)
    shot("keyboard")
    for n, key in enumerate(["Down", "Right", "Right", "Up", "Left", "Up", "Left", "Down", "Down", "Down", "Down", "Down", "Right"]):
        F.hold(0, [key], 4)
        F.run(40)
        shot(f"{n:02d}_{key}")
