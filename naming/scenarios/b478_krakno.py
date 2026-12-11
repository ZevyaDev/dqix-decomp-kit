import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b478_krak", os.path.join(os.path.dirname(__file__), "b478_krak.py"))
K = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K)

START = K.START


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(K.OUT, "krak_no"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    last = [None]

    def wait(frames):
        for _ in range(frames):
            F.run(1)
            line = K.status(con)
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
    F.move_to(0, tz=9.12)
    F.move_to(0, tx=1.74)
    F.align(0, tx=1.74)
    F.move_to(0, tz=7.92)
    F.hold(0, ["Up"], 2)
    wait(4)
    for n in range(2):
        press("A", 90, f"talk{n}")
    press("Down", 30, "no_cursor")
    press("A", 300, "no")
    press("A", 120, "after")
    press("A", 120, "after2")
    log.close()
