import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
START = B.START


class Run:
    def __init__(self, name):
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b510", name))

    def shot(self, F, tag):
        from PIL import Image
        os.makedirs(self.out, exist_ok=True)
        con = F.cons[0]
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{con.frames}_{tag}.png"))

    def log(self, F, tag):
        con = F.cons[0]
        os.makedirs(self.out, exist_ok=True)
        with open(os.path.join(self.out, "run.log"), "a") as fh:
            fh.write(f"f{con.frames} {tag}\n")
        self.shot(F, tag)

    def keys(self, F, keys, frames=40):
        for i, key in enumerate(keys):
            B.press(F, key)
            F.run(frames)
            self.log(F, f"k{i}_{key}")


def begin(F):
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    F.run(30)
