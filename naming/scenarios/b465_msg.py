import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("battle", os.path.join(HERE, "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
WINDOW = 0x021152F4
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b465", "msg"))
LAST = {}


def shot(F, name):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))


def log(F, fh):
    con = F.cons[0]
    v = con.read(WINDOW + 0x19B2, 1)[0]
    if LAST.get("v") != v:
        fh.write(f"f{con.frames} window+19b2 {v}\n")
        LAST["v"] = v
        shot(F, f"b{v}")


def step(F, fh, n):
    for _ in range(n):
        F.run(1)
        log(F, fh)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        log(F, fh)
        for _ in range(120):
            if B.byte(F, B.BATTLE):
                break
            F.hold(0, ["Left"], 4)
            log(F, fh)
        for _ in range(900):
            if B.round_over(F):
                break
            step(F, fh, 1)
        for _ in range(4):
            if B.finished(F):
                break
            B.attack_turn(F)
            for _ in range(3000):
                if B.round_over(F):
                    break
                step(F, fh, 1)
        for _ in range(40):
            if B.byte(F, B.BATTLE) == 0:
                break
            if B.byte(F, B.PHASE) == B.WON:
                B.press(F, "A")
            step(F, fh, 30)
