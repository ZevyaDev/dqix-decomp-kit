import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b494_krak", os.path.join(os.path.dirname(__file__), "b494_krak.py"))
K = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K)

START = K.START
OUT = os.path.join(kitpaths.SP, "names", "b494", "records")


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(OUT)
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
    for n in range(3):
        press("Down", 30, None)
    press("A", 300, "recipes")
    press("B", 400, "back")
    press("B", 300, "closed")
    log.close()
