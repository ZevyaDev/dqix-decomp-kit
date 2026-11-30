import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b13", "R3")
EQUIP_MENU_UI = 0x023531E4
FRAME = 0x1A34
MODE = 0x3DB8
CELL = 0x3DBB
TAB = 0x3DBC
MARK = (0, 255, 101)
STEPS = [("X", 60), ("Down", 20), ("A", 90), ("A", 120), ("A", 90), ("Down", 30), ("Right", 30), ("Right", 30),
         ("Down", 30), ("Right", 30), ("Up", 30), ("Up", 30)]


def run_stem():
    stem = os.path.join(OUT, "equipframe")
    n = 2
    while os.path.exists(stem + ".log"):
        stem = os.path.join(OUT, f"equipframe.r{n}")
        n += 1
    return stem


def marks(image):
    xs, ys = set(), set()
    for y in range(192, 384):
        for x in range(256):
            if image.getpixel((x, y)) == MARK:
                xs.add(x)
                ys.add(y - 192)
    return sorted(xs), sorted(ys)


def spans(values):
    out = []
    for v in values:
        if out and v == out[-1][1] + 1:
            out[-1][1] = v
        else:
            out.append([v, v])
    return " ".join(f"{a}-{b}" if a != b else f"{a}" for a, b in out)


def dump(F, stem, tag, lines):
    from PIL import Image
    con = F.cons[0]
    mode, _, _, cell, tab = struct.unpack("<BBBbB", con.read(EQUIP_MENU_UI + MODE, 5))
    frame = struct.unpack("<8i", con.read(EQUIP_MENU_UI + FRAME + 0x18, 32))
    target = " ".join(str(v >> 12) for v in frame[:4])
    current = " ".join(str(v >> 12) for v in frame[4:])
    px = bytes(con.screen())
    image = Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB")
    xs, ys = marks(image)
    lines.append(f"f{con.frames} {tag}: mode {mode} cell {cell} tab {tab}; frame +0x18..+0x24 {target}; "
                 f"+0x28..+0x34 {current}; marks x {spans(xs)} lower y {spans(ys)}")
    image.save(f"{stem}_f{con.frames}_{tag}.png")


def play(F):
    os.makedirs(OUT, exist_ok=True)
    stem = run_stem()
    lines = []
    F.run(30)
    for n, (key, wait) in enumerate(STEPS):
        F.hold(0, [key], 3)
        F.run(wait)
        dump(F, stem, f"{n:02d}{key}", lines)
    with open(stem + ".log", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
