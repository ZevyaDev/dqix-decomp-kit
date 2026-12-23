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
UI = 0x23951B0
WINDOW_CONFIG = UI + 0x188 + 0xA0
STACK = UI + 0x1D60


class Run:
    def __init__(self, name):
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b501", name))

    def shot(self, F, tag):
        from PIL import Image
        os.makedirs(self.out, exist_ok=True)
        con = F.cons[0]
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{con.frames}_{tag}.png"))

    def log(self, F, tag):
        con = F.cons[0]
        config = bytes(con.read(WINDOW_CONFIG, 0x12))
        stack = bytes(con.read(STACK, 0x10))
        pairs = [int.from_bytes(config[i:i + 2], "little") for i in range(0, 16, 2)]
        line = (f"f{con.frames} {tag} cursorWindow {config[0x10]} nextWindow {config[0x11]} pairs {pairs} "
                f"stack {list(stack[:stack[8] + 1])} depth {stack[8]}")
        os.makedirs(self.out, exist_ok=True)
        with open(os.path.join(self.out, "run.log"), "a") as fh:
            fh.write(line + "\n")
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
