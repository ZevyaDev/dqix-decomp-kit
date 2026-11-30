import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
HG = load("b8R3_hootingham")
START = HG.START
OUT = os.path.join(kitpaths.SP, "names", "b13", "O3", "hgtarget")
TARGET_ROWS = (1, 0, 1)


def snap(F, tag):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{tag}.png")
    n = 2
    while os.path.exists(path):
        path = os.path.join(OUT, f"{tag}.r{n}.png")
        n += 1
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(path)


def play(F):
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for r, rows in enumerate(TARGET_ROWS):
        B.wait(F, "menu", lambda: B.round_over(F), 4000)
        if B.finished(F) or HG.u32(F, HG.stats(F, HG.LAURA) + 0x14) & 1:
            break
        HG.heal(F)
        B.choose(F)
        B.choose(F)
        B.wait(F, "target list", lambda: B.hand(F) is not None, 120, 2)
        for _ in range(rows):
            B.move(F, "Down")
        snap(F, f"round{r}_target")
        B.press(F, "A")
        F.run(30)
        snap(F, f"round{r}_chosen")
        for _ in range(0, 4000, 4):
            if B.round_over(F):
                break
            if HG.u16(F, HG.stats(F, HG.LAURA)) < 60:
                HG.heal(F)
            F.run(4)
