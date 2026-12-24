import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
CHURCH = 0x02388B9C
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b606", "J", "church"))
LAST = {}


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "church.log"), "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def state(F):
    return tuple(F.cons[0].read(CHURCH + at, 1)[0] for at in (0x588, 0x580))


def text(F, offset):
    con = F.cons[0]
    buffer = struct.unpack("<I", con.read(CHURCH + 0x7C, 4))[0]
    if not 0x02000000 <= buffer < 0x02400000:
        return ""
    return bytes(con.read(buffer + offset, 0x400)).split(b"\0")[0].decode("latin1").replace("\n", "\\n")


def watch(F, frames):
    con = F.cons[0]
    for _ in range(frames):
        F.run(1)
        now = state(F)
        if now != LAST.get("state"):
            LAST["state"] = now
            write(f"f{con.frames} state {now[0]} step {now[1]:#x}")
            if now[0] == 4 and now[1] == 1:
                write(f"f{con.frames} message {text(F, 0)}")


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))


def press(F, key, wait, name):
    F.cons[0].set_keys([key])
    watch(F, 3)
    F.cons[0].set_keys([])
    watch(F, wait)
    write(f"f{F.cons[0].frames} {key} {name} state {state(F)}")
    shot(F, name)


def until(F, name, wanted):
    for i in range(16):
        if state(F) in wanted:
            break
        press(F, "A", 100, f"{name}{i}")
    watch(F, 100)
    shot(F, f"{name}_done")


def play(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    watch(F, 1)
    shot(F, "boot")
    for i in range(3):
        press(F, "A", 90, f"talk{i}")
    watch(F, 90)
    press(F, "Down", 20, "on_divination")
    press(F, "A", 150, "divination")
    until(F, "divined", ((2, 1),))
    press(F, "Up", 20, "on_confession")
    press(F, "A", 150, "confession")
    for i in range(16):
        if state(F) == (3, 4):
            break
        press(F, "A", 200, f"confess{i}")
    watch(F, 150)
    shot(F, "continue_question")
    press(F, "B", 60, "declined")
    for i in range(6):
        watch(F, 100)
        shot(F, f"rest{i}")
