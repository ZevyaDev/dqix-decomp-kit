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
F1 = load("O1_forced")
BUFFS = load("b11M6_buffs")
START = B.START
KHEG, MELANIE, NATALIA, GARREK = 0, 1, 2, 3
ROUNDS = int(os.environ.get("B14M4_ROUNDS", "8"))
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M4", "burn"))

FEEL_THE_BURN = (("ability", 9, 3), ("ability", 1, 0))
DEFENCE = 0xA


def log(F, tag):
    con = F.cons[0]
    st = F1.stats(F, NATALIA)
    line = (f"{tag} f{con.frames} natalia {st:#x} hp {F1.u16(F, st)} +0x14 {F1.u32(F, st + 0x14):#010x} "
            f"+0x22 {F1.u16(F, st + 0x22):#06x} +0x24 {con.read(st + 0x24, 1)[0]} +0x63 {con.read(st + 0x63, 1)[0]}")
    with open(os.path.join(OUT, "burn.log"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(line + "\n")


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def command(F, plan, tag):
    if plan[0] == "defend":
        return BUFFS.pick(F, ("Down", 2))
    page, row = plan[1], plan[2]
    BUFFS.pick(F, ("Right", 1))
    B.wait(F, "list", lambda: B.hand(F) is not None, 900)
    for _ in range(page - 1):
        B.press(F, "Right")
        F.run(15)
    if row:
        B.move(F, "Down", row)
    F.run(20)
    shot(F, tag)
    return BUFFS.pick(F)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "burn.log"), "w").close()
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    raised = False
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        log(F, f"round {turn} start")
        if raised:
            break
        B.choose(F)
        command(F, ("defend",), "")
        command(F, ("defend",), "")
        command(F, FEEL_THE_BURN[1 if turn else 0], f"r{turn}_natalia_burn")
        command(F, ("defend",), "")
        log(F, f"round {turn} commanded")
        for n in range(0, 4000, 4):
            F1.put(F, F1.stats(F, NATALIA) + DEFENCE, "<H", 0)
            if B.round_over(F):
                break
            if n % 48 == 0:
                shot(F, f"r{turn:02d}")
            F.run(4)
        raised = F.cons[0].read(F1.stats(F, NATALIA) + 0x24, 1)[0] > 0
    log(F, "end")
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
