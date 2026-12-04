import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b462")
RESOURCES = 0x022A6C28
MUSIC = 0x02109BF4
WINDOW = 0x0210781C
TAG = "records"
STEPS = [
    ("A", 300, "monsters"), ("B", 400, "back0"),
    ("Down", 30, None), ("A", 300, "wardrobe"), ("B", 400, "back1"),
    ("Down", 30, None), ("A", 300, "items"), ("B", 400, "back2"),
    ("Down", 30, None), ("A", 300, "alchenomicon"), ("B", 400, "back3"),
    ("Down", 30, None), ("A", 300, "accolades"), ("B", 400, "back4"),
    ("Down", 30, None), ("A", 300, "quests"), ("B", 400, "back5"),
    ("Down", 30, None), ("A", 300, "pals"), ("B", 400, "back6"),
    ("Down", 30, None), ("A", 60, "clear"), (None, 340, "clearend"), ("B", 400, "back7"),
    ("Up", 30, None), ("A", 300, "pals2"), ("B", 400, "back8"),
    ("Down", 30, None), ("A", 60, "clear2"), (None, 340, "clear2end"), ("B", 400, "back9"),
    ("B", 300, "closed"),
]


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def ptr(v):
    return 0x02000000 <= v < 0x02400000


def run_dir(tag):
    path = os.path.join(OUT, tag)
    n = 2
    while os.path.exists(path):
        path = os.path.join(OUT, f"{tag}.r{n}")
        n += 1
    os.makedirs(path)
    return path


def status(con):
    task = u32(con, RESOURCES + 0x3B3C)
    if not ptr(task):
        return "no task"
    t = bytes(con.read(task, 0xC0))
    line = (f"task {task:#x} +0 {t[0]} +1 {t[1]} +1c {struct.unpack_from('<I', t, 0x1C)[0]:#x} "
            f"+20 {struct.unpack_from('<i', t, 0x20)[0]} +24 {t[0x24]} +25 {t[0x25]} +26 {t[0x26]} "
            f"+28 {struct.unpack_from('<h', t, 0x28)[0]:#x} +2a {struct.unpack_from('<h', t, 0x2A)[0]:#x} "
            f"+2c {t[0x2C:0x3C].hex()} +3c {t[0x3C]} +3d {t[0x3D]} "
            f"+40 {struct.unpack_from('<i', t, 0x40)[0]:#x} +44 {struct.unpack_from('<i', t, 0x44)[0]:#x} "
            f"+48 {struct.unpack_from('<i', t, 0x48)[0]:#x} +4c {struct.unpack_from('<i', t, 0x4C)[0]:#x} "
            f"+58 {struct.unpack_from('<i', t, 0x58)[0]:#x} +5c {struct.unpack_from('<i', t, 0x5C)[0]:#x} "
            f"+60 {struct.unpack_from('<i', t, 0x60)[0]:#x} +64 {struct.unpack_from('<i', t, 0x64)[0]:#x} "
            f"+68 {struct.unpack_from('<i', t, 0x68)[0]:#x} +70 {t[0x70:0x98].hex()} +98 {t[0x98:0xA0].hex()} "
            f"+a0 {struct.unpack_from('<I', t, 0xA0)[0]:#x} +a4 {struct.unpack_from('<I', t, 0xA4)[0]:#x} "
            f"+a8 {struct.unpack_from('<H', t, 0xA8)[0]:#x} +ac {struct.unpack_from('<I', t, 0xAC)[0]:#x} "
            f"+b0 {struct.unpack_from('<I', t, 0xB0)[0]:#x} +b4 {struct.unpack_from('<I', t, 0xB4)[0]:#x} "
            f"+b8 {struct.unpack_from('<I', t, 0xB8)[0]:#x} +bc {t[0xBC]}")
    r = struct.unpack_from("<I", t, 0x1C)[0]
    if ptr(r):
        b = bytes(con.read(r + 0xB10, 0x1C))
        line += (f" | records {r:#x} state {struct.unpack_from('<b', b, 0)[0]} step {b[1]:#x} +b13 {b[3]} "
                 f"+b14 {struct.unpack_from('<h', b, 4)[0]:#x} +b16 {struct.unpack_from('<h', b, 6)[0]:#x} "
                 f"flags {struct.unpack_from('<I', b, 8)[0]:#x} +b28 {b[0x18]} +b29 {b[0x19]}")
    w = u32(con, WINDOW)
    if ptr(w):
        line += f" | window +19b2 {con.read(w + 0x19B2, 1)[0]} +19c5 {con.read(w + 0x19C5, 1)[0]}"
    line += f" | music {struct.unpack('<h', bytes(con.read(MUSIC + 0xB8, 2)))[0]:#x}"
    return line


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = run_dir(TAG)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    last = [None]

    def wait(frames):
        for _ in range(frames):
            F.run(1)
            line = status(con)
            if line != last[0]:
                log.write(f"f{con.frames} {line}\n")
                log.flush()
                last[0] = line

    def press(key, frames, name):
        if key:
            F.hold(0, [key], 3)
            log.write(f"f{con.frames} press {key}\n")
        wait(frames)
        if name:
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(out, f"f{con.frames:05d}_{name}.png"))
            log.write(f"f{con.frames} shot {name}\n")

    wait(30)
    press("X", 60, "menu")
    press("Right", 20, None)
    press("Down", 20, "pick")
    press("A", 400, "records")
    for key, frames, name in STEPS:
        press(key, frames, name)
    log.close()
