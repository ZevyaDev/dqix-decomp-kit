import os

import kitpaths

BLANK = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b526", "blank")) + ".sav"

if not os.path.exists(BLANK):
    os.makedirs(os.path.dirname(BLANK), exist_ok=True)
    with open(BLANK, "wb") as f:
        f.write(b"\xff" * 0x80000)

START = {"save": BLANK}


def play(F):
    import dqix_flows
    T = dqix_flows.T
    F.run(T["power_on_to_title"])
    F.hold(0, ["Start"], 4)
    F.run(T["title_start_to_log_list"] + 200)
    for n in range(4):
        F.hold(0, ["A"], 4)
        F.run(150)
    F.hold(0, ["A"], 4)
    F.run(300)
    for key in ["Down", "A", "Right", "Right", "A", "Down", "A"] + ["A"] * 12 + ["Start", "A", "A"]:
        F.hold(0, [key], 4)
        F.run(160)
    F.run(1800)
