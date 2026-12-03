"""Title menu in title state 5 (forced by a poke): the log list with 'Continue your adventure.' that
func_ov004_0216b498 builds with its last afb0 argument 0 when data_ov004_02171034 + 3 is 5.

Starts like M1_titleidle (saves/dq9ds_kheg_aug30.sav, power on to the title, Start). From the
Start press on, every frame it reads the title state byte data_ov004_02171034 + 3 (0x02171037);
the first time it reads 1 (the value func_ov004_0216dad0 stores for this save) it writes 5 there,
once, and logs the frame. The game itself stores 5 only in func_ov004_0216df7c. It then waits for
the menu, saves both screens to $SP/names/b448/titlestate5/menu.png, idles 360 frames (idle.png),
presses A with the cursor still on 'Continue your adventure.' and saves after_a.png 240 frames later."""
import os

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
TITLE_STATE = 0x02171037
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b448", "titlestate5"))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "titlestate5.log"), "a") as fh:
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
    con = F.cons[0]
    F.run(T["power_on_to_title"])
    F.hold(0, ["Start"], 4)
    poked = False
    for _ in range(T["title_start_to_log_list"] + 240):
        if not poked and con.read(TITLE_STATE, 1)[0] == 1:
            con.write(TITLE_STATE, bytes([5]))
            poked = True
            write(f"f{con.frames} state 1 -> poked 5")
        F.run(1)
    shot(F, "menu")
    F.run(360)
    shot(F, "idle")
    F.hold(0, ["A"], 4)
    F.run(240)
    shot(F, "after_a")
