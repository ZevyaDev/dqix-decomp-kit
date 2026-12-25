import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = os.path.join(kitpaths.SP, "names", "b611", "L", "input")
KEYBOARD = 0x02250BFC
SETTINGS = 0x02290CFC
SCROLL_BAR = 0x02290CF4
ADDRESS_PAGE = 0x02290C98


def play(F):
    import dqix_flows
    from PIL import Image

    T = dqix_flows.T
    con = F.cons[0]
    out = kitpaths.fresh(OUT)
    os.makedirs(out)
    lines = []

    def word(address):
        return struct.unpack("<I", bytes(con.read(address, 4)))[0]

    def state():
        keyboard, settings, bar, page = (word(a) for a in (KEYBOARD, SETTINGS, SCROLL_BAR, ADDRESS_PAGE))
        parts = []
        if keyboard:
            block = bytes(con.read(keyboard + 0x11C, 6))
            parts.append(f"keyboard key={block[0]:02x} set={block[1]} cursor={block[5]}")
        if page:
            parts.append(f"digits={bytes(con.read(page + 8, 12)).hex()}")
        if settings:
            parts.append(f"address={bytes(con.read(settings + 0x4C0, 4)).hex()}")
        if bar:
            parts.append(f"thumb={con.read(bar + 0x1A, 1)[0]}")
        return " ".join(parts)

    last = [None]

    def step(frames):
        for _ in range(frames):
            F.run(1)
            now = state()
            if now != last[0]:
                lines.append(f"{con.frames} {now}")
                last[0] = now

    def snap(label):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames}_{label}.png"))
        lines.append(f"{con.frames} shot {label}")

    def tap(x, y, frames, label):
        lines.append(f"{con.frames} tap {x},{y} {label}")
        con.touch(x, y)
        step(6)
        con.touch()
        step(frames)
        snap(label)

    def press(key, frames, label):
        lines.append(f"{con.frames} press {key} {label}")
        F.hold(0, [key], 3)
        step(frames)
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
        press("A", 300, "connection_list")
        press("A", 300, "settings")
        tap(220, 67, 300, "keyboard")
        tap(17, 133, 40, "shift")
        tap(40, 112, 40, "key_after_shift")
        press("Y", 40, "y_on")
        press("Y", 40, "y_off")
        tap(17, 112, 40, "caps")
        tap(64, 179, 300, "cancelled")
        tap(180, 122, 120, "auto_ip_no")
        tap(228, 152, 300, "keypad")
        for x, y, label in ((96, 132, "one"), (96, 156, "zero"), (160, 156, "next"), (96, 156, "zero"),
                            (160, 156, "next"), (96, 156, "zero"), (160, 156, "next"), (96, 80, "seven")):
            tap(x, y, 40, label)
        tap(192, 179, 300, "address_ok")
        tap(247, 110, 120, "scroll_bar")
    finally:
        with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
