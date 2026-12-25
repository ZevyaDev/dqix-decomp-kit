import os

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = os.path.join(kitpaths.SP, "names", "b610", "I", "item_refused")


def play(F):
    import dqix_flows
    from PIL import Image

    T = dqix_flows.T
    con = F.cons[0]
    out = kitpaths.fresh(OUT)
    os.makedirs(out)
    lines = []

    def snap(label):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames}_{label}.png"))
        lines.append(f"{con.frames} shot {label}")

    def tap(x, y, frames, label):
        lines.append(f"{con.frames} tap {x},{y} {label}")
        con.touch(x, y)
        F.run(6)
        con.touch()
        F.run(frames)
        snap(label)

    try:
        F.run(T["power_on_to_title"])
        F.hold(0, ["Start"], 4)
        F.run(T["title_start_to_log_list"])
        F.hold(0, ["A"], 4)
        F.run(T["title_start_to_log_list"])
        for _ in range(2):
            F.hold(0, ["Down"], 3)
            F.run(T["menu_cursor_step"])
        F.hold(0, ["A"], 3)
        F.run(900)
        F.hold(0, ["A"], 3)
        F.run(300)
        F.hold(0, ["A"], 3)
        F.run(300)
        snap("settings")
        tap(228, 152, 60, "ip_address_edit_auto_yes")
        tap(180, 122, 60, "auto_ip_no")
        tap(228, 152, 300, "ip_address_edit_auto_no")
    finally:
        with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
