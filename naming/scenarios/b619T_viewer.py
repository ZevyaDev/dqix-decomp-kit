import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
TABLES = 0x02194560
DECOMPRESS_BY_NAME = 0x020D9538
CLAW_PAGES = 28
CLAW_ROWS = 3
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b619", "T", "viewer"))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{name}.png"))


def ram(address):
    return 0x02000000 <= address < 0x02400000


def text(con, address, size=40):
    return bytes(con.read(address, size)).split(b"\0")[0].decode("shift_jis", "replace")


def viewer(F):
    return struct.unpack("<I", bytes(F.cons[0].read(GAME_STATE, 4)))[0]


def page(F):
    return struct.unpack("<i", bytes(F.cons[0].read(viewer(F) + 0x1A4, 4)))[0]


def mode(F):
    return struct.unpack("<i", bytes(F.cons[0].read(viewer(F) + 0x194, 4)))[0]


def log(F, tag):
    con = F.cons[0]
    v = bytes(con.read(viewer(F), 0x358))
    write(f"f{con.frames} {tag} mode {mode(F)} page {page(F)} info {v[0x19c:0x1a1].hex()}")
    model, = struct.unpack_from("<I", v, 0x30)
    if not ram(model):
        return
    m = bytes(con.read(model, 0x5C))
    w = struct.unpack("<23I", m)
    ids = struct.unpack("<10i", bytes(con.read(w[8], 40))) if ram(w[8]) else ()
    triangles, quads, motion = struct.unpack_from("<HHh", m, 0x34)
    write(f"    type {m[0x1c]} reload {m[0x2c]} triangles {triangles} quads {quads} motion {motion} paused {m[0x3a]} "
          f"gender {m[0x3b]} hair {m[0x3c]} battle {w[18]} hands {w[21]} {w[22]} ids {ids}")


def tables(F):
    con = F.cons[0]
    entries, presets, entry_count, preset_count = struct.unpack("<IIii", bytes(con.read(viewer(F) + 0x3C, 16)))
    pointer, = struct.unpack("<I", bytes(con.read(TABLES, 4)))
    write(f"tables {viewer(F) + 0x3C:#x} pointer {pointer:#x} entries {entries:#x} count {entry_count} "
          f"presets {presets:#x} count {preset_count}")
    for i in range(12):
        label, name, entry, on, to = struct.unpack("<IIHBB", bytes(con.read(entries + 12 * i, 12)))
        shown = text(con, label) if ram(label) else None
        file = text(con, name) if ram(name) else None
        write(f"    entry {i} label {shown!r} file {file!r} id {entry} page {on} next {to}")


def probe_of(F):
    for cell in type(F).run.__closure__ or ():
        if type(cell.cell_contents).__name__ == "Probe":
            return cell.cell_contents
    return None


def watch_files(F):
    con = F.cons[0]
    probe = probe_of(F)
    if probe is None:
        return
    forward = probe.hit
    point = con.add_breakpoint(DECOMPRESS_BY_NAME)

    def hit(brk):
        if brk.id != point:
            forward(brk)
            return
        name, = struct.unpack("<I", bytes(con.read(con.regs()["sp"] + 4, 4)))
        write(f"f{con.frames} archive file {text(con, name)!r}")

    probe.hit = hit


def press(F, keys, frames, name=None):
    F.hold(0, keys, 3)
    F.run(frames)
    log(F, "+".join(keys))
    if name:
        shot(F, name)


def move(F, key, count):
    for _ in range(count):
        F.hold(0, [key], 3)
        F.run(12)
    log(F, f"{key} x{count}")


def back_to(F, target):
    for _ in range(12):
        if page(F) == target and mode(F) == 0:
            return
        press(F, ["B"], 40)


def pause(F, name):
    press(F, ["A"], 20, f"{name}_playing")
    press(F, ["R", "A"], 10, f"{name}_paused")
    F.run(30)
    log(F, "waited 30")
    shot(F, f"{name}_pausedlater")
    press(F, ["R"], 10, f"{name}_step1")
    press(F, ["R"], 10, f"{name}_step2")
    press(F, ["R", "A"], 20, f"{name}_resumed")


def play(F):
    con = F.cons[0]
    poked = False
    for _ in range(120):
        F.run(1)
        if not poked and con.read(GAME_STATE + 4, 1)[0] == 6:
            con.write(GAME_STATE + 4, bytes([0]))
            poked = True
            write(f"f{con.frames} game mode 6 -> wrote 0")
    F.hold(0, ["A"], 3)
    F.run(87)
    for _ in range(5):
        F.hold(0, ["Down"], 3)
        F.run(27)
    F.hold(0, ["A"], 3)
    for _ in range(9000):
        if viewer(F):
            break
        F.run(1)
    F.run(60)
    log(F, "top menu")
    tables(F)
    watch_files(F)
    press(F, ["A"], 40)
    press(F, ["A"], 40)
    press(F, ["A"], 120, "pc")
    press(F, ["Select"], 40)
    move(F, "Down", 1)
    press(F, ["A"], 40, "info")
    move(F, "Down", 4)
    press(F, ["A"], 40, "memoryview")
    press(F, ["B"], 40)
    press(F, ["B"], 40, "pcmemory")
    move(F, "Down", 12)
    press(F, ["A"], 40)
    move(F, "Right", CLAW_PAGES)
    move(F, "Down", CLAW_ROWS)
    press(F, ["A"], 120, "claw")
    press(F, ["B"], 40)
    move(F, "Down", 2)
    press(F, ["A"], 40)
    move(F, "Down", 1)
    press(F, ["A"], 40)
    move(F, "Down", 3)
    press(F, ["A"], 120, "pcmotion")
    pause(F, "pc")
    back_to(F, 4)
    move(F, "Down", 1)
    press(F, ["R", "A"], 180, "doll")
    press(F, ["A"], 40)
    press(F, ["A"], 40)
    press(F, ["A"], 60, "dollmotion")
    pause(F, "doll")
    back_to(F, 1)
    move(F, "Down", 2)
    press(F, ["A"], 60)
    move(F, "Down", 1)
    press(F, ["R", "A"], 120, "monster")
    pause(F, "monster")
    back_to(F, 1)
    move(F, "Down", 2)
    press(F, ["A"], 40)
    press(F, ["A"], 40)
    press(F, ["R", "A"], 60, "eventcamera")
    back_to(F, 1)
    move(F, "Down", 1)
    press(F, ["A"], 40, "presetpage")
    press(F, ["A"], 40, "presetchosen")
