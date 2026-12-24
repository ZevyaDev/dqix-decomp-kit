import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_ayla.sav"}
LIST = 0x02388BBC
FIELDS = [("state", 0x17A, "B"), ("step", 0x17B, "B"), ("family", 0x17D, "b"), ("flags", 0x17E, "B"),
          ("w170", 0x170, "h"), ("t172", 0x172, "h"), ("t174", 0x174, "h"), ("t176", 0x176, "h"),
          ("t178", 0x178, "h"), ("k160", 0x160, "I"), ("n180", 0x180, "h"), ("p7c", 0x7C, "B"),
          ("s7d", 0x7D, "B"), ("b82", 0x82, "B"), ("b90", 0x90, "B"), ("b91", 0x91, "B"), ("b92", 0x92, "B"),
          ("p48", 0x48, "I"), ("p4c", 0x4C, "I"), ("pb8", 0xB8, "I"), ("pbc", 0xBC, "I"), ("pd0", 0xD0, "I")]
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b603", "P", "monsterlist"))


def play(F):
    from PIL import Image
    import dqix_flows
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    lines = []

    def get(addr, form):
        return struct.unpack("<" + form, con.read(addr, struct.calcsize(form)))[0]

    def note(tag, shot=False):
        values = " ".join(f"{name}={get(LIST + off, form):{'x' if name[0] == 'p' or name == 'flags' else 'd'}}"
                          for name, off, form in FIELDS)
        model = get(LIST + 0x40, "I")
        turn = get(model + 0x54, "i") if 0x02000000 <= model < 0x02400000 else None
        lines.append(f"f{con.frames} {tag}: {values} turn={turn}")
        if shot:
            Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))

    def press(key, wait):
        F.hold(0, [key], 3)
        F.run(wait)

    def watch(keys, frames, tag):
        for i in range(0, frames, 2):
            con.set_keys(keys)
            F.run(2)
            note(f"{tag}{i}")
        con.set_keys([])

    try:
        dqix_flows.boot_all(F)
        F.run(300)
        for _ in range(3):
            press("B", 60)
        F.run(600)
        press("X", 60)
        press("Right", 20)
        press("Down", 20)
        press("A", 400)
        for _ in range(4):
            press("A", 120)
        press("B", 200)
        note("records", True)
        F.hold(0, ["A"], 3)
        watch([], 300, "open")
        note("view", True)
        press("A", 300)
        note("list", True)
        watch(["R"], 30, "r")
        note("r_held", True)
        watch([], 6, "r_off")
        watch(["L"], 16, "l")
        note("l_held", True)
        watch([], 6, "l_off")
        watch(["L", "R"], 40, "lr")
        watch([], 6, "lr_off")
        note("lr_done", True)
        watch(["Y"], 4, "y")
        watch([], 6, "y_off")
        press("Right", 200)
        note("page2", True)
        press("Down", 100)
        note("down", True)
        press("Select", 200)
        note("sorted", True)
        press("B", 300)
        note("back", True)
        press("Down", 30)
        press("A", 300)
        note("family", True)
        press("Down", 30)
        note("family2", True)
        press("A", 300)
        note("familylist", True)
        press("B", 300)
        note("familyback", True)
    finally:
        with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
