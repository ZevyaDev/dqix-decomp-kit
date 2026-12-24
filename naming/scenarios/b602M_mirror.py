import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = 0x02391A50
STEP, ENTRY, COUNT = 0x6EFE, 0x6EFF, 0x6F00
TARGET = 0x6EFC
ROUNDS = 4


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G = load("grotto")
M = load("b11M6_buffs")
B = M.B
START = G.START


def play(F):
    from PIL import Image
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b602", "M", "mirror"))
    os.makedirs(out, exist_ok=True)
    con, plain = F.cons[0], F.run
    G.play(F)
    last = [0]
    since = [None]

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{tag}.png"))

    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def run(frames):
            result = None
            for _ in range(frames):
                result = plain(1)
                step = con.read(SCENE + STEP, 1)[0]
                if step != last[0]:
                    target = int.from_bytes(con.read(SCENE + TARGET, 2), "little", signed=True)
                    battle = int.from_bytes(con.read(SCENE + 0x29C, 4), "little")
                    index = int.from_bytes(con.read(SCENE + 0x55D8, 4), "little")
                    action = int.from_bytes(con.read(battle + 0x821C + index * 0x28, 2), "little")
                    log.write(f"f{con.frames} step {last[0]} -> {step} entry {con.read(SCENE + ENTRY, 1)[0]} "
                              f"count {con.read(SCENE + COUNT, 1)[0]} target {target} action {action:#x}\n")
                    log.flush()
                    last[0] = step
                    since[0] = con.frames
                    shot(f"step{step}")
                elif since[0] is not None and con.frames - since[0] in (30, 60, 90, 120):
                    shot(f"step{step}_{con.frames - since[0]}")
            return result

        F.run = run
        try:
            for turn in range(ROUNDS):
                B.wait(F, "round", lambda: B.round_over(F), 4000)
                if B.finished(F):
                    break
                B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
                B.choose(F)
                M.command(F, ("ability", 1, 0) if turn else ("ability", 6, 3))
                shot(f"round{turn}")
                for _ in range(3):
                    M.command(F, ("defend",))
            B.wait(F, "last round", lambda: B.round_over(F), 4000)
        finally:
            F.run = plain
