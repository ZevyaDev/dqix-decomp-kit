import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location(
    "b459_recruit", os.path.join(os.path.dirname(__file__), "b459_recruit.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

BLANK = os.path.join(kitpaths.SP, "names", "b488", "blank.sav")
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b488", "flags"))
MENU = 0x022A4590

if not os.path.exists(BLANK):
    os.makedirs(os.path.dirname(BLANK), exist_ok=True)
    with open(BLANK, "wb") as f:
        f.write(b"\xff" * 0x80000)

START = {"save": BLANK}


def play(F):
    import dqix_flows
    T = dqix_flows.T
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "flags.log"), "w", encoding="utf-8", newline="\n")
    F.run(T["power_on_to_title"])
    F.hold(0, ["Start"], 4)
    F.run(T["title_start_to_log_list"] + 200)
    for n in range(4):
        F.hold(0, ["A"], 4)
        F.run(150)
    R.shot(con, OUT, "list")
    F.hold(0, ["A"], 4)
    last = None
    for _ in range(300):
        F.run(1)
        now = R.fields(con, MENU)
        if now != last:
            log.write(f"f{con.frames} {now}\n")
            last = now
    R.shot(con, OUT, "loaded")
    import struct
    SCENE = 0x022A3558
    GS = 0x020F33D8

    def line():
        u32 = lambda a: struct.unpack("<I", con.read(a, 4))[0]
        return (f"f{con.frames} mode {con.read(GS + 4, 1)[0]} step {struct.unpack('<b', con.read(MENU + 0xC58, 1))[0]} "
                f"+28 {con.read(SCENE + 0x28, 1)[0]} +40 {u32(SCENE + 0x40):#x} +b4 {u32(SCENE + 0xB4):#x} "
                f"+b8 {u32(SCENE + 0xB8):#x} +44 {list(con.read(SCENE + 0x44, 8))}")

    log.write("start " + line() + "\n")
    done = False
    for n, key in enumerate(["A"] * 15 + ["Start", "A", "A"] + ["A"] * 40):
        F.hold(0, [key], 4)
        for m in range(4):
            F.run(40)
            log.write(f"press {n} {key} " + line() + "\n")
            log.flush()
            if struct.unpack("<b", con.read(MENU + 0xC58, 1))[0] >= 11:
                done = True
                break
        if done:
            break
    prev = None
    for _ in range(600):
        F.run(1)
        now = line().split(" ", 1)[1]
        if now != prev:
            log.write(line() + "\n")
            log.flush()
            prev = now
    log.close()
