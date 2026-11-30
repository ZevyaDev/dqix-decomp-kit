import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
GAME_RESOURCES = 0x022A6C28
SUB_SCREEN_DISPLAY = GAME_RESOURCES + 0x36D0
ICON_FLAGS = 0xA96
MEMBER_ICON_BITS = 0x18C
OUT = os.path.join(kitpaths.SP, "names", "b13", "M1")


def log_path():
    path = os.path.join(OUT, "mapicons.log")
    n = 2
    while os.path.exists(path):
        path = os.path.join(OUT, f"mapicons.r{n}.log")
        n += 1
    return path


def play(F):
    import dqix_flows
    con = F.cons[0]
    lines = []
    seen = [None]
    step = F.run

    def u32(addr):
        return struct.unpack("<I", con.read(addr, 4))[0]

    def in_ram(addr):
        return 0x02000000 <= addr < 0x02400000

    def sample():
        display = u32(SUB_SCREEN_DISPLAY)
        if not in_ram(display):
            return
        flags = con.read(display + ICON_FLAGS, 1)[0]
        members = []
        for i in range(4):
            obj = u32(GAME_STATE + 8 + 4 * i)
            bits = u32(obj + MEMBER_ICON_BITS) & 0x18 if in_ram(obj) else None
            members.append(f"{i}:{obj:08x}/{bits if bits is None else hex(bits)}")
        state = (display, flags, tuple(members))
        if state != seen[0]:
            seen[0] = state
            lines.append(f"f{con.frames} display {display:08x} +a96 {flags:#04x} " + " ".join(members))

    def run(frames):
        result = None
        left = frames
        while left > 0:
            n = min(left, 2)
            result = step(n)
            left -= n
            sample()
        return result

    F.run = run
    try:
        dqix_flows.boot_all(F)
        dqix_flows.leave_church(F, 0)
        dqix_flows.church_to_inn(F, 0)
        F.run(120)
    finally:
        F.run = step
        with open(log_path(), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
