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
ASLEEP_CASTS = 2
ROUNDS = 12
OUT = os.path.join(kitpaths.SP, "names", "b13", "O3", "snooze2")


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def obj(F, index):
    return u32(F, GAME_STATE + 8 + 4 * index)


def flags(F, index):
    return u32(F, u32(F, obj(F, index) + 0x138) + 0x14)


def animation(F, index):
    name = u32(F, obj(F, index) + 0x14)
    if not 0x02000000 <= name < 0x02400000:
        return "-"
    return F.cons[0].read(name, 24).split(b"\0")[0].decode("ascii", "replace")


def stem():
    path = os.path.join(OUT, "snooze2")
    n = 2
    while os.path.exists(path + ".log"):
        path = os.path.join(OUT, f"snooze2.r{n}")
        n += 1
    return path


def snap(F, base, tag):
    from PIL import Image
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        f"{base}_f{F.cons[0].frames:05d}_{tag}.png")


def command_round(F, snooze):
    B.choose(F)
    for i in MENU_ORDER:
        last = i == MENU_ORDER[-1]
        if snooze is not None and i == MELANIE:
            B.choose(F, ("Down", 1))
            B.choose(F, ("Down", 2 if snooze == 0 else 0), last=last)
        elif snooze is None:
            B.choose(F, last=last)
        else:
            B.choose(F, ("Down", 2), last=last)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    base = stem()
    lines = []
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)

    asleep_casts = 0
    for turn in range(ROUNDS):
        if flags(F, SLIME) & ASLEEP:
            asleep_casts += 1
        snooze = turn if asleep_casts <= ASLEEP_CASTS else None
        lines.append(f"f{F.cons[0].frames} round {turn} {'snooze' if snooze is not None else 'attack'} "
                     f"slime flags {flags(F, SLIME):#x} animation {animation(F, SLIME)}")
        command_round(F, snooze)
        seen = animation(F, SLIME)
        for step in range(0, 3000, 4):
            now = animation(F, SLIME)
            if now != seen:
                lines.append(f"f{F.cons[0].frames} slime animation {seen} -> {now}, flags {flags(F, SLIME):#x}")
                snap(F, base, f"r{turn}_{now}")
                seen = now
            if step % 96 == 0 and snooze is not None:
                snap(F, base, f"r{turn}_s{step:04d}")
            if B.round_over(F):
                break
            F.run(4)
        else:
            raise RuntimeError(f"snooze2: no end of round {turn} after 3000 frames")
        if B.finished(F):
            break

    with open(base + ".log", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
