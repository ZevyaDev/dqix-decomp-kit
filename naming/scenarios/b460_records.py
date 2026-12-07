import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b460")
RESOURCES = 0x022A6C28
GAME_STATE = 0x020F33D8
FLAGS = 0x02108844 + 0x8C
WIRELESS = 0x020FEFEC


def run_dir(tag):
    path = os.path.join(OUT, tag)
    n = 2
    while os.path.exists(path):
        path = os.path.join(OUT, f"{tag}.r{n}")
        n += 1
    os.makedirs(path)
    return path


def flag(con, index):
    return con.read(FLAGS + index // 8, 1)[0] >> (index % 8) & 1


def text(con, addr, n=0x40):
    raw = bytes(con.read(addr, n))
    return raw.split(b"\0")[0].decode("latin-1")


def records_object(con):
    task, = struct.unpack("<I", bytes(con.read(RESOURCES + 0x3B3C, 4)))
    if not 0x02000000 <= task < 0x02400000:
        return None
    r, = struct.unpack("<I", bytes(con.read(task + 0x1C, 4)))
    return r if 0x02000000 <= r < 0x02400000 else None


def status(con):
    r = records_object(con)
    if r is None:
        return "no records object"
    state = struct.unpack("<b", bytes(con.read(r + 0xB10, 1)))[0]
    step = con.read(r + 0xB11, 1)[0]
    b14, b16 = struct.unpack("<hh", bytes(con.read(r + 0xB14, 4)))
    b18, b1c, b20, b24 = struct.unpack("<Iiii", bytes(con.read(r + 0xB18, 16)))
    b04, b08, b0c = struct.unpack("<III", bytes(con.read(r + 0xB04, 12)))
    b8, = struct.unpack("<I", bytes(con.read(r + 0xB8, 4)))
    title = struct.unpack("<I", bytes(con.read(GAME_STATE + 0x75E0, 4)))[0] >> 23
    line = (f"object {r:#x} state {state} step {step:#x} +0xb14 {b14:#x} +0xb16 {b16:#x} flags {b18:#x} +0xb20 {b20} "
            f"+0xb24 {b24} +0xb04 {b04:#x} +0xb08 {b08:#x} +0xb0c {b0c:#x} | title {title:#x} "
            f"flag 0x113b {flag(con, 0x113B)} flag 0x796 {flag(con, 0x796)}")
    if 0x02000000 <= b04 < 0x02400000:
        count = struct.unpack("<h", bytes(con.read(b04 + 0x68, 2)))[0]
        ids = struct.unpack("<4h", bytes(con.read(b04 + 0x6A, 8)))
        line += f" | script +0x68 {count} +0x6a {[hex(i) for i in ids]}"
    if 0x02000000 <= b8 < 0x02400000:
        line += f" | +0xb8 '{text(con, b8)}'"
    if 0x02000000 <= b0c < 0x02400000:
        head = bytes(con.read(b0c, 12)).hex()
        line += f" | +0xb0c record {head} +0xc '{text(con, b0c + 0xC, 0x38)}' +0x44 '{text(con, b0c + 0x44, 0x100)}'"
    return line


def records(F, tag, boot, settle=0):
    from PIL import Image
    con = F.cons[0]
    out = run_dir(tag)
    log = open(os.path.join(out, f"{tag}.log"), "w", encoding="utf-8")
    last = [None]

    def check():
        line = status(con)
        if line != last[0]:
            log.write(f"f{con.frames} {line}\n")
            log.flush()
            last[0] = line

    def wait(frames):
        for _ in range(frames):
            F.run(1)
            check()

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        log.write(f"f{con.frames} shot {name}\n")
        log.flush()

    def press(key, frames, name=None):
        F.hold(0, [key], 3)
        wait(frames)
        if name:
            shot(name)

    if boot:
        import dqix_flows
        dqix_flows.boot_all(F)
        F.run(300)
        for _ in range(3):
            F.hold(0, ["B"], 3)
            F.run(60)
    else:
        F.run(30)
    F.run(settle)
    log.write(f"f{con.frames} start: title {struct.unpack('<I', bytes(con.read(GAME_STATE + 0x75E0, 4)))[0] >> 23:#x} "
              f"flag 0x113b {flag(con, 0x113B)} flag 0x796 {flag(con, 0x796)} "
              f"story {struct.unpack('<i', bytes(con.read(GAME_STATE + 0x5CBC, 4)))[0]:#x}\n")
    press("X", 60, "menu")
    press("Right", 20)
    press("Down", 20, "pick")
    press("A", 400, "records")
    for n in range(4):
        press("A", 120, f"a{n}")
    press("B", 200, "closed")
    log.close()


def play(F):
    records(F, "host", False)
