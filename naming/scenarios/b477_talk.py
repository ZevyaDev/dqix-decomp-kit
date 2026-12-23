import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
RES = 0x022A6C28
WINDOW = 0x021152F4
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b477", "talk"))
_last = {}
TARGETS = [
    ("visitor5c", 1.65, 13.3, "Up", 14),
    ("visitor5b", -1.55, 13.3, "Up", 14),
    ("visitor59", -4.5, 5.1, "Up", 14),
    ("erinn", 0.0, 7.92, "Up", 2),
    ("pavo", 3.63, 7.92, "Right", 2),
]


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "talk.log"), "a") as fh:
        fh.write(line + "\n")


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def snap(con):
    task = u32(con, RES + 0x3710)
    if not 0x02000000 <= task < 0x02400000:
        return "no task"
    b = bytes(con.read(task, 0x13C))
    win = bytes(con.read(WINDOW + 0x998, 0xC))
    words = struct.unpack("<3i", win)
    tables = u32(con, RES + 0x44C4)
    counts = ""
    npc = u32(con, task + 0x114)
    if 0x02000000 <= tables < 0x02400000 and 0x02000000 <= npc < 0x02400000:
        nid = struct.unpack("<H", bytes(con.read(npc, 2)))[0]
        if nid < 0x100:
            a = con.read(tables + nid // 2, 1)[0]
            c = con.read(tables + 0x80 + nid // 2, 1)[0]
            counts = f" id {nid:#x} A {(a & 15) if nid % 2 else a >> 4} B {(c & 15) if nid % 2 else c >> 4}"
    return (f"task {task:x} +0 {b[0]} +1 {b[1]} +2 {b[2]} +3 {b[3]} +114 {struct.unpack_from('<I', b, 0x114)[0]:x} "
            f"+118 {struct.unpack_from('<I', b, 0x118)[0]:x} step {struct.unpack_from('<i', b, 0x11c)[0]} "
            f"+120 {struct.unpack_from('<i', b, 0x120)[0]} +124 {struct.unpack_from('<i', b, 0x124)[0]} "
            f"+128 {b[0x128]} +129 {b[0x129]} +12c {struct.unpack_from('<i', b, 0x12c)[0]} +130 {b[0x130]} "
            f"+137 {b[0x137]} +138 {b[0x138]} +139 {b[0x139]} | win +998 {words[0]} +99c {words[1]} +9a0 {words[2]}{counts}")


def watch(F, frames):
    con = F.cons[0]
    for _ in range(frames):
        F.run(1)
        line = snap(con)
        if line != _last.get("line"):
            _last["line"] = line
            write(f"f{con.frames} {line}")


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, f"{name}.png"))
    write(f"f{con.frames} shot {name} hero {F.pos(0)}")


def press(F, key, wait):
    F.cons[0].set_keys([key])
    watch(F, 3)
    F.cons[0].set_keys([])
    watch(F, wait)


def talk(F, name, sx, sz, face, presses):
    F.move_to(0, tz=sz + 1.2)
    F.move_to(0, tx=sx)
    F.move_to(0, tz=sz)
    press(F, face, 6)
    shot(F, f"{name}_00_facing")
    press(F, "A", 40)
    shot(F, f"{name}_01_talk")
    for i in range(presses):
        press(F, "A", 30)
        if i in (0, 2, 5):
            shot(F, f"{name}_02_a{i}")
        if snap(F.cons[0]).split(" +1 ")[1][0] == "1" and u32(F.cons[0], WINDOW + 0x998) == 0:
            break
    watch(F, 30)
    shot(F, f"{name}_03_end")
    F.close(0)
    watch(F, 30)


def play(F):
    watch(F, 30)
    for name, sx, sz, face, presses in TARGETS:
        write(f"f{F.cons[0].frames} target {name} stand {sx} {sz} hero {F.pos(0)}")
        talk(F, name, sx, sz, face, presses)
