import os
import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
SHOTS = kitpaths.fresh(os.path.join(kitpaths.SP, "names/b6/N6/shots/N6_wfc_entry"))


def snap(F, label):
    from PIL import Image
    os.makedirs(SHOTS, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    image = Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB")
    image.save(os.path.join(SHOTS, f"f{con.frames}_{label}.png"))


def tap(F, x, y):
    F.cons[0].touch(x, y)
    F.run(6)
    F.cons[0].touch()


def play(F):
    import dqix_flows
    T = dqix_flows.T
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
    for _ in range(2):
        F.hold(0, ["A"], 3)
        F.run(300)
    snap(F, "settings")
    tap(F, 190, 36)
    F.run(900)
    snap(F, "tested")
    F.hold(0, ["A"], 3)
    F.run(300)
    snap(F, "back_to_settings")
    F.hold(0, ["A"], 3)
    F.run(300)
    snap(F, "keyboard")
    tap(F, 18, 84)
    F.run(60)
    snap(F, "caps")
    tap(F, 20, 108)
    F.run(60)
    snap(F, "shift")
    tap(F, 50, 180)
    F.run(300)
    snap(F, "cancelled")
    tap(F, 180, 122)
    F.run(120)
    snap(F, "auto_ip_no")
    tap(F, 228, 152)
    F.run(300)
    snap(F, "ip_keypad")
    tap(F, 100, 80)
    F.run(60)
    snap(F, "digit")
    F.hold(0, ["B"], 3)
    F.run(300)
    snap(F, "end")
