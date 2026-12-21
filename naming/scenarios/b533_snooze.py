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
START = B.START
GAME_STATE = 0x020F33D8
KHEG, MELANIE, NATALIA, GARREK = 0, 1, 2, 3
SLIME = 0xC0
MENU_ORDER = (KHEG, GARREK, NATALIA, MELANIE)
ASLEEP = 0x10
DEFEND_ROUNDS = 3
ROUNDS = 14
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b533", "snooze"))


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def obj(F, index):
    return u32(F, GAME_STATE + 8 + 4 * index)


def flags(F, index):
    return u32(F, u32(F, obj(F, index) + 0x138) + 0x14)


def snap(F, tag):
    from PIL import Image
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{F.cons[0].frames:05d}_{tag}.png"))


def command_round(F, plan, casts):
    B.choose(F)
    for i in MENU_ORDER:
        last = i == MENU_ORDER[-1]
        if plan == "snooze" and i == MELANIE:
            B.choose(F, ("Down", 1))
            B.choose(F, ("Down", 2 if casts == 0 else 0), last=last)
        elif plan == "attack":
            B.choose(F, last=last)
        else:
            B.choose(F, ("Down", 2), last=last)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    lines = []
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    slept = 0
    casts = 0
    for turn in range(ROUNDS):
        if flags(F, SLIME) & ASLEEP:
            slept += 1
        plan = "snooze" if slept == 0 else "defend" if slept <= DEFEND_ROUNDS else "attack"
        lines.append(f"f{F.cons[0].frames} round {turn} {plan} slime flags {flags(F, SLIME):#x}")
        command_round(F, plan, casts)
        casts += plan == "snooze"
        for step in range(0, 3000, 4):
            if step % 96 == 0:
                snap(F, f"r{turn}_s{step:04d}")
            if B.round_over(F):
                break
            F.run(4)
        else:
            raise RuntimeError(f"b533_snooze: no end of round {turn} after 3000 frames")
        if B.finished(F):
            break
    with open(os.path.join(OUT, "snooze.log"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
