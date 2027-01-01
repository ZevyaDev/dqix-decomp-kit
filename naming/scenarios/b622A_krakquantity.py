import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
MENU = 0x021D83EC
TRIES = 24


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b622", "A", "krakquantity"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    last = [None]

    def u32(a):
        return struct.unpack("<I", bytes(con.read(a, 4)))[0]

    def menu():
        m = u32(MENU)
        return bytes(con.read(m, 0x440)) if 0x02000000 <= m < 0x02400000 else None

    def status():
        b = menu()
        if b is None:
            return "no menu"
        h = lambda o: struct.unpack_from("<h", b, o)[0]
        w = lambda o: struct.unpack_from("<I", b, o)[0]
        return (f"state {b[0x38F]} step {b[0x390]} flags {struct.unpack_from('<H', b, 0x394)[0]:#x} "
                f"message {h(0x37E)} category {h(0x362):#x} item {h(0x364):#x} recipe {h(0x36A):#x} page {b[0x388]}/{b[0x389]} "
                f"quantity {b[0x38B]} bg {b[0x397]} sort {b[0x386]} first {w(0x2C):#x} pagefirst {w(0x30):#x}")

    def wait(frames):
        for _ in range(frames):
            F.run(1)
            line = status()
            if line != last[0]:
                log.write(f"f{con.frames} {line}\n")
                log.flush()
                last[0] = line

    def press(key, frames, name=None):
        F.hold(0, [key], 3)
        log.write(f"f{con.frames} press {key}\n")
        wait(frames)
        if name:
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(out, f"f{con.frames:05d}_{name}.png"))
            log.write(f"f{con.frames} shot {name}\n")

    def at(*steps):
        b = menu()
        return b is not None and (b[0x38F], b[0x390]) in steps

    def until(key, *steps):
        for _ in range(TRIES):
            if at(*steps):
                return True
            press(key, 90)
        log.write(f"f{con.frames} not reached {steps}\n")
        return False

    wait(30)
    F.move_to(0, tz=9.12)
    F.move_to(0, tx=1.74)
    F.align(0, tx=1.74)
    F.move_to(0, tz=7.92)
    F.hold(0, ["Up"], 2)
    wait(4)
    until("A", (4, 1))
    press("A", 120, "categories")
    for _ in range(4):
        press("Down", 20)
    press("A", 120, "recipes")
    press("Select", 120, "sorted")
    press("Select", 120, "sorted_back")
    press("Right", 60, "next_page")
    press("Left", 60, "first_page")
    until("A", (10, 9))
    wait(30)
    for n, key in enumerate(("Up", "Down", "Down", "Left", "Right")):
        press(key, 40, f"recipe_quantity{n}_{key}")
    press("B", 90, "recipe_cancelled")
    until("B", (4, 1))
    press("Down", 30)
    press("A", 120, "luck")
    until("A", (5, 1))
    wait(30)
    b = menu()
    ids_p, counts_p, entries_p = struct.unpack_from("<III", b, 0x48)
    pick = None
    for c in range(9):
        entries = struct.unpack("<H", bytes(con.read(entries_p + 2 * c, 2)))[0]
        counts = list(bytes(con.read(u32(counts_p + 4 * c), entries))) if entries else []
        log.write(f"f{con.frames} category {c} entries {entries} counts {counts}\n")
        for index in range(8, len(counts)):
            if pick is None and counts[index] >= 3:
                pick = (c, index)
    log.write(f"f{con.frames} pick {pick}\n")
    if pick:
        for _ in range(pick[0]):
            press("Down", 25)
        until("A", (5, 3))
        wait(40)
        press("Left", 60, "last_page")
        press("Right", 60, "wrapped_page")
        for _ in range(pick[1] // 8):
            press("Right", 40)
        for _ in range(pick[1] % 8):
            press("Down", 30)
        press("A", 120, "how_many")
        for n, key in enumerate(("Up", "Up", "Down", "Down", "Down", "Left", "Right")):
            press(key, 40, f"ingredient_quantity{n}_{key}")
        press("B", 90, "ingredient_cancelled")
    for _ in range(6):
        press("B", 90)
    log.close()
