import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "K", "panel"))
WHOLE_PARTY = 0x02389460
PROFILE = 0x02388BAC + 0xD28
OPEN_METHODS = 0x021FD79C
REFRESH_METHODS = 0x021FD7B4


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def shot(name):
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))

        def panel(base):
            v = bytes(con.read(base, 0x620))
            text, loaded, step, task = struct.unpack_from("<Iiii", v, 0x5D8)
            return (f"page +3c {struct.unpack_from('<I', v, 0x3C)[0]} banks +40 {struct.unpack_from('<III', v, 0x40)} "
                    f"characterData +5d4 {struct.unpack_from('<I', v, 0x5D4)[0]:#x} text +5d8 {text:#x} "
                    f"loaded +5dc {loaded} step +5e0 {step} task +5e4 {task} "
                    f"time +60e {struct.unpack_from('<HBB', v, 0x60E)} "
                    f"layers {v[0x134 + 0x1C]:#x} {v[0x154 + 0x1C]:#x} b2 {v[0x78 + 0xB2]} strings +4c {v[0x4C:0x64].hex()} "
                    f"window layer +178 {struct.unpack_from('<I', v, 0x178)[0]:#x} +110 {struct.unpack_from('<I', v, 0x110)[0]:#x}")

        def run(base, frames):
            last = None
            for _ in range(frames):
                F.run(1)
                now = panel(base)
                if now != last:
                    log.write(f"f{con.frames} {base:#x} {now}\n")
                    last = now
            log.flush()

        def tap(key, wait, name, base=None):
            F.hold(0, [key], 3)
            if base:
                run(base, wait)
            else:
                F.run(wait)
            shot(name)

        F.run(30)
        tap("X", 60, "menu")
        tap("Down", 20, "down0")
        tap("Down", 20, "down1")
        tap("A", 90, "attributes")
        for n in range(4):
            tap("Down", 20, f"member{n}")
        tap("A", 120, "whole_party", WHOLE_PARTY)
        for n in range(4):
            tap("B", 60, f"back{n}")
        tap("X", 60, "menu_again")
        tap("Right", 15, "right")
        tap("Down", 15, "misc0")
        tap("Down", 15, "misc1")
        tap("A", 90, "misc")
        for n in range(4):
            tap("Down", 20, f"misc_down{n}")
        F.hold(0, ["A"], 3)
        forced = False
        for _ in range(240):
            F.run(1)
            table = struct.unpack("<6I", bytes(con.read(OPEN_METHODS, 24)))
            if not forced and all(0x021E0000 <= w < 0x02200000 for w in (table[0], table[2], table[4])):
                log.write(f"f{con.frames} open methods {[hex(w) for w in table]}\n")
                for methods in (OPEN_METHODS, REFRESH_METHODS):
                    con.write(methods + 16, bytes(con.read(methods + 8, 8)))
                forced = True
                log.write(f"f{con.frames} page 2 methods replaced with page 1 methods\n")
            now = panel(PROFILE)
            log.write(f"f{con.frames} {PROFILE:#x} {now}\n")
        log.flush()
        shot("profile")
        F.run(60)
        shot("profile_later")
