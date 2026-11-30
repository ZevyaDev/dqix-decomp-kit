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
F1 = load("O1_forced")
BUFFS = load("b11M6_buffs")
START = B.START
KHEG, MELANIE, NATALIA, GARREK = 0, 1, 2, 3
SLIME_HP = 3000
ROUNDS = int(os.environ.get("B14O3_ROUNDS", "7"))
ZERO_ZONE_BIT = 0x200
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "O3", "warcry"))

WAR_CRY_FIRST = ("ability", 9, 3)
WAR_CRY_AGAIN = ("ability", 1, 0)
INSULATLE_FIRST = ("spell", 4, 1)
INSULATLE_AGAIN = ("spell", 1, 0)


def log(F, tag):
    con = F.cons[0]
    lines = [f"{tag} f{con.frames}"]
    for index, name in ((KHEG, "kheg"), (GARREK, "garrek"), (NATALIA, "natalia"), (MELANIE, "melanie"),
                        (F1.SLIME, "slime")):
        st = F1.stats(F, index)
        lines.append(f"  {name} {st:#x} hp {F1.u16(F, st)} mp {F1.u16(F, st + 2)} "
                     f"+0x14 {F1.u32(F, st + 0x14):#010x} +0x18 {F1.u32(F, st + 0x18):#010x} "
                     f"+0x22 {F1.u16(F, st + 0x22):#06x} +0x78 {con.read(st + 0x78, 1)[0]} "
                     f"+0x9b {con.read(st + 0x9B, 1)[0]}")
    with open(os.path.join(OUT, "warcry.log"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def command(F, plan, tag, last=False):
    kind = plan[0]
    if kind == "defend":
        return BUFFS.pick(F, ("Down", 2))
    page, row = plan[1], plan[2]
    BUFFS.pick(F, ("Down", 1) if kind == "spell" else ("Right", 1))
    B.wait(F, "list", lambda: B.hand(F) is not None, 900)
    for _ in range(page - 1):
        B.press(F, "Right")
        F.run(15)
    if row:
        B.move(F, "Down", row)
    F.run(20)
    shot(F, tag)
    if last:
        B.press(F, "A")
        return None
    return BUFFS.pick(F)


def zero_zone(F, index):
    st = F1.stats(F, index)
    F1.put(F, st + 0x78, "<B", 5)
    F1.put(F, st + 0x9B, "<B", 0)
    F1.put(F, st + 0x18, "<I", F1.u32(F, st + 0x18) | ZERO_ZONE_BIT)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "warcry.log"), "w").close()
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        F1.put(F, F1.stats(F, F1.SLIME), "<H", SLIME_HP)
        if turn == 0:
            zero_zone(F, MELANIE)
        log(F, f"round {turn} start")
        B.choose(F)
        first = turn == 0
        command(F, WAR_CRY_FIRST if first else WAR_CRY_AGAIN, f"r{turn}_kheg_warcry")
        command(F, ("defend",), "")
        command(F, ("defend",), "")
        command(F, INSULATLE_FIRST if first else INSULATLE_AGAIN, f"r{turn}_melanie_insulatle", last=True)
        B.wait(F, "round start", lambda: B.hand(F) is None, 120, 2)
        log(F, f"round {turn} commanded")
        for n in range(0, 4000, 4):
            if B.round_over(F):
                break
            if n % 32 == 0:
                shot(F, f"r{turn:02d}")
            F.run(4)
    log(F, "end")
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
