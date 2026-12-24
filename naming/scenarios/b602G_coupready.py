import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


S = load("b13S_status")
B, F1 = S.B, S.F1
START = S.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b602", "G", "coupready"))
PANELS = 0x023951B0 + 0x958
PANEL_SIZE = 0x448
PALETTE = 0x05000600 + 0x142
ROUNDS = 2
PLANS = [S.D, S.D, S.ATTACK, S.D]


def log(F, tag):
    con = F.cons[0]
    lines = [f"{tag} f{con.frames} palette {con.read(PALETTE, 4).hex()}"]
    for i in range(4):
        panel = PANELS + i * PANEL_SIZE
        member = F1.u32(F, panel + 0x4C)
        top = con.read(panel + 0x18, 1)[0]
        flags = con.read(F1.stats(F, member) + 0x3B, 1)[0]
        lines.append(f"  panel {panel:#x} member {member} window {con.read(panel + 0x10 + top, 1)[0]} "
                     f"stats+0x3b {flags:#04x} +0x430 {con.read(panel + 0x430, 4).hex()} "
                     f"+0x434 {con.read(panel + 0x434, 4).hex()}")
    with open(os.path.join(OUT, "run.log"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def play(F):
    os.makedirs(OUT, exist_ok=True)
    S.OUT = OUT
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for turn in range(ROUNDS + 1):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        slime = F1.stats(F, F1.SLIME)
        F1.put(F, slime, "<H", S.SLIME_HP)
        F1.put(F, slime + 0x14, "<I", F1.u32(F, slime + 0x14) | S.ASLEEP)
        F1.put(F, slime + 0x5D, "<B", 3)
        F1.put(F, slime + 0x80, "<B", 0)
        B.choose(F)
        S.lend(F, S.ORDER[turn])
        for member, plan in enumerate(PLANS):
            if turn in (0, ROUNDS) and member in (0, 3):
                B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
                F.run(20)
                for n in range(12):
                    log(F, f"round {turn} choice {member}")
                    if n % 4 == 0:
                        S.shot(F, f"t{turn}m{member}")
                    F.run(5)
            S.command(F, plan)
        for _ in range(0, 4000, 4):
            if B.round_over(F):
                break
            F.run(4)
