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


G = load("grotto")
M = load("b11M6_buffs")
B = M.B
START = G.START
GAME_STATE = 0x020F33D8
ZOMA = 0xC0
COMBATANTS = (0, 1, 2, 3, ZOMA)
ROUNDS = 10
PINCUSHION = ("ability", 12, 3)
REMEMBERED = ("ability", 1, 0)
DEFENDS = [("defend",)] * 3
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b602", "N", "pincushion"))


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def stats(F, index):
    return u32(F, u32(F, GAME_STATE + 8 + 4 * index) + 0x138)


def hp(F, index):
    return struct.unpack("<H", F.cons[0].read(stats(F, index), 2))[0]


def state(F):
    return " | ".join(f"{index:#x} hp {hp(F, index)} +18 {u32(F, stats(F, index) + 0x18):#x}" for index in COMBATANTS)


def shot(F, tag):
    from PIL import Image
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{F.cons[0].frames:05d}_{tag}.png"))


def play(F):
    os.makedirs(OUT, exist_ok=True)
    G.play(F)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        for turn in range(ROUNDS):
            B.wait(F, "round", lambda: B.round_over(F), 4000)
            if B.finished(F):
                break
            before = hp(F, ZOMA)
            log.write(f"f{F.cons[0].frames} r{turn} start {state(F)}\n")
            B.choose(F)
            for plan in [REMEMBERED if turn else PINCUSHION] + DEFENDS:
                M.command(F, plan)
            shot(F, f"r{turn}_commanded")
            for n in range(0, 4000, 4):
                if B.round_over(F):
                    break
                if n % 32 == 0:
                    shot(F, f"r{turn}")
                F.run(4)
            log.write(f"f{F.cons[0].frames} r{turn} end {state(F)}\n")
            log.flush()
            if hp(F, ZOMA) < before:
                break
