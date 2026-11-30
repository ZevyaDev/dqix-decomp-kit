import os

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = os.path.join(kitpaths.SP, "names", "b13", "R4", "wfc_titles")


def fresh(base):
    path, n = base, 1
    while os.path.exists(path):
        n += 1
        path = f"{base}.r{n}"
    return path


def tap(F, x, y):
    F.cons[0].touch(x, y)
    F.run(6)
    F.cons[0].touch()


def play(F):
    import dqix_flows
    from PIL import Image

    T = dqix_flows.T
    con = F.cons[0]
    out = fresh(OUT)
    os.makedirs(out)
    lines = []

    def snap(label):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames}_{label}.png"))
        lines.append(f"{con.frames} shot {label}")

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
        lines.append(f"{con.frames} press A (connection settings)")
        F.hold(0, ["A"], 3)
        F.run(300)
        snap("step1")
        lines.append(f"{con.frames} tap Connection 2")
        tap(F, 128, 63)
        F.run(300)
        snap("conn2")
        lines.append(f"{con.frames} press A (Search for an Access Point)")
        F.hold(0, ["A"], 3)
        F.run(300)
        snap("conn2_search")
        F.run(600)
        snap("conn2_aplist")
        for i in range(3):
            lines.append(f"{con.frames} press B")
            F.hold(0, ["B"], 3)
            F.run(300)
            snap(f"back{i}")
        lines.append(f"{con.frames} tap Connection 1")
        tap(F, 46, 63)
        F.run(300)
        lines.append(f"{con.frames} press A (connection 1)")
        F.hold(0, ["A"], 3)
        F.run(300)
        snap("conn1")
    finally:
        with open(os.path.join(out, "titles.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
