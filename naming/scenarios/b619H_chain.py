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


Z = load("b496_zoma3")
B = Z.B
START = Z.START
DISPLAY = 0x02398A4C
STATE = DISPLAY + 0x6E8
SPRITE_SIZE = 0x88
SPRITES = 13
SHOT_FRAMES = {1, 3, 5, 6, 8, 10, 12, 20}
MAX_SHOTS = 90


class Recorder:
    def __init__(self, F):
        self.F = F
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b619", "H", "chain"))
        os.makedirs(self.out, exist_ok=True)
        self.fh = open(os.path.join(self.out, "run.log"), "a", encoding="utf-8")
        self.last = None
        self.shots = 0

    def shot(self, tag):
        from PIL import Image
        con = self.F.cons[0]
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{con.frames}_{tag}.png"))
        self.shots += 1

    def sample(self):
        if not B.byte(self.F, B.BATTLE):
            return
        con = self.F.cons[0]
        state = struct.unpack("<BBhh", bytes(con.read(STATE, 6)))
        if state == self.last:
            return
        level, previous, appear, hide = state
        changed = self.last is None or self.last[:2] != state[:2]
        self.last = state
        if not level:
            if changed:
                self.fh.write(f"f{con.frames} level 0 previous {previous} appear {appear} hide {hide}\n")
                self.fh.flush()
            return
        raw = bytes(con.read(DISPLAY, SPRITE_SIZE * SPRITES))
        places = []
        for i in range(SPRITES):
            x, y, z = struct.unpack_from("<3i", raw, i * SPRITE_SIZE + 0x1C)
            alpha = struct.unpack_from("<h", raw, i * SPRITE_SIZE + 0x82)[0]
            places.append(f"{i}:{x / 4096:g},{y / 4096:g},{z / 4096:g} a{alpha}")
        self.fh.write(f"f{con.frames} level {level} previous {previous} appear {appear} hide {hide} {' | '.join(places)}\n")
        self.fh.flush()
        if self.shots < MAX_SHOTS and (changed or 30 - appear in SHOT_FRAMES or 0 < hide < 5):
            self.shot(f"level{level}_appear{appear}_hide{hide}")

    def until(self, reached, limit):
        for _ in range(0, limit, 4):
            if reached():
                return True
            for _ in range(4):
                self.F.run(1)
                self.sample()
        return reached()


def play(F):
    recorder = Recorder(F)
    try:
        Z.G.play(F)
        for turn in range(Z.ROUNDS):
            if not recorder.until(lambda: B.round_over(F), 4000) or B.finished(F):
                break
            B.choose(F)
            for plan in Z.PLANS[turn]:
                Z.order(F, plan)
        recorder.until(lambda: B.round_over(F), 4000)
    except RuntimeError as error:
        recorder.fh.write(f"f{F.cons[0].frames} stopped: {error}\n")
    finally:
        recorder.fh.close()
