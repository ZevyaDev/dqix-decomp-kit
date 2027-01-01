import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
MENU = 0x021D83EC


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b622", "A", "recordrecipes"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    last = [None]

    def u32(a):
        return struct.unpack("<I", bytes(con.read(a, 4)))[0]

    def groups(b):
        array, count = struct.unpack_from("<I", b, 0x108)[0], struct.unpack_from("<H", b, 0x114)[0]
        if not 0x02000000 <= array < 0x02400000 or not 0 < count < 200:
            return "none"
        g = bytes(con.read(array, count * 0x18))
        flags = {struct.unpack_from("<h", g, n * 0x18)[0]: g[n * 0x18 + 0x16] for n in range(count)}
        return " ".join(f"{i:x}:{flags[i]:x}" for i in (0x50, 0x4F, 0xE, 0xF, 0x15, 0x41, 0x42) if i in flags)

    def status():
        m = u32(MENU)
        if not 0x02000000 <= m < 0x02400000:
            return "no menu"
        b = bytes(con.read(m, 0x440))
        return (f"state {b[0x38F]} step {b[0x390]} flags {struct.unpack_from('<H', b, 0x394)[0]:#x} "
                f"category {struct.unpack_from('<h', b, 0x366)[0]:#x} page {b[0x388]}/{b[0x389]} groups {groups(b)}")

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

    wait(30)
    press("X", 60, "menu")
    press("Right", 20)
    press("Down", 20, "pick")
    press("A", 400, "records")
    for _ in range(3):
        press("Down", 30)
    press("A", 300, "categories")
    press("A", 180, "all_recipes")
    press("Right", 60, "next_page")
    press("B", 120, "back")
    press("Down", 30)
    press("A", 120, "weapons")
    press("A", 180, "subcategory")
    for _ in range(5):
        press("B", 120)
    log.close()
