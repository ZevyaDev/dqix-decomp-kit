"""Title menu: delete the adventure log, then watch the title menu that follows.

Starts like M1_titleidle (saves/dq9ds_kheg_aug30.sav, power on to the title, Start). On the log
list ('Continue your adventure.' / 'Delete adventure log.' / 'Configure Nintendo Wi-Fi Connection
settings.') it presses Down and A (Delete adventure log.), then follows the STEPS below, saving
both screens after every step to $SP/names/b448/deletelog/<step>.png and logging the frame and the
title state byte data_ov004_02171034 + 3 (0x02171037) to deletelog.log. The save is a copy, so the
deletion does not touch the play data."""
import os

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
TITLE_STATE = 0x02171037
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b448", "deletelog"))
# (name, keys, frames held, frames waited after)
STEPS = [
    ("01_down", ["Down"], 4, 60),
    ("02_a_delete", ["A"], 4, 120),
    ("03_up", ["Up"], 4, 60),
    ("04_a_yes", ["A"], 4, 360),
    ("05_up", ["Up"], 4, 60),
    ("06_a_yes", ["A"], 4, 300),
    ("07_a", ["A"], 4, 240),
    ("08_wait", [], 0, 600),
]


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "deletelog.log"), "a") as fh:
        fh.write(line + "\n")


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"{name}.png"))
    write(f"f{con.frames} shot {name} state {con.read(TITLE_STATE, 1)[0]}")


def play(F):
    import dqix_flows
    T = dqix_flows.T
    F.run(T["power_on_to_title"])
    F.hold(0, ["Start"], 4)
    F.run(T["title_start_to_log_list"])
    F.run(120)
    shot(F, "00_list")
    for name, keys, held, wait in STEPS:
        if keys:
            F.hold(0, keys, held)
        F.run(wait)
        shot(F, name)
