import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location(
    "b14O5_recruitcursor", os.path.join(os.path.dirname(__file__), "b14O5_recruitcursor.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
MENU = B.MENU
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b615", "U", "recruittouch"))
STEPS = [("touch", 128, 112, "gender2"), ("touch", 10, 180, "nothing"), ("touch", 160, 172, "ok"),
         ("touch", 168, 70, "body4"), ("key", "Right", 60, "body5"), ("key", "A", 150, "bodydone"),
         ("key", "Up", 60, "tabrow"), ("key", "Left", 60, "tableft"), ("touch", 88, 90, "hair7"),
         ("touch", 128, 16, "tab1"), ("touch", 220, 172, "cancel")]


def play(F):
    from PIL import Image
    import dqix_flows
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    lines = []

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))

    def fields():
        raw = con.read(MENU + 0xBEC, 0x40)
        count, pages, cols, rows = struct.unpack("<4i", raw[0:16])
        col, row = struct.unpack("<2i", raw[0x18:0x20])
        step = struct.unpack("<b", con.read(MENU + 0xC58, 1))[0]
        touched, = struct.unpack("<i", con.read(MENU + 0xD8C, 4))
        flags, = struct.unpack("<I", con.read(MENU + 0xD9C, 4))
        return (f"step {step} +0xd8c {touched} flags {flags:#x}; cursor count {count} pages {pages} cols {cols} "
                f"rows {rows} col {col} row {row} +0x3c {raw[0x3C]} +0x3d {raw[0x3D]}; "
                f"+0xda0.. {list(con.read(MENU + 0xDA0, 16))}")

    def watch(frames, tag):
        last = None
        for _ in range(frames):
            F.run(1)
            now = fields()
            if now != last:
                lines.append(f"f{con.frames} {tag}: {now}")
                last = now

    F.run(30)
    for _ in range(3):
        if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
            break
        F.hold(0, ["Down"], 20)
        F.run(20)
    else:
        raise RuntimeError("b615U_recruittouch: Patty did not answer")
    for key, wait in B.PART + B.TO_GENDER:
        F.hold(0, [key], 3)
        F.run(wait)
    lines.append(f"f{con.frames} gender: {fields()}")
    shot("gender")
    for kind, a, b, tag in STEPS:
        if kind == "touch":
            con.touch(a, b)
            watch(6, tag)
            con.touch()
            watch(144, tag)
        else:
            F.hold(0, [a], 3)
            watch(b, tag)
        shot(tag)
    with open(os.path.join(OUT, "recruittouch.log"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
