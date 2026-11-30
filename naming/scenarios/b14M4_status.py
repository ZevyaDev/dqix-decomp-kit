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
ASLEEP = 0x10
SUPER_HIGH_TENSION = 0x1000000
SPELLS_BLOCKED = 0x100
ROUNDS = int(os.environ.get("B14M4_ROUNDS", "16"))
TAIL_FRAMES = 900
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M4", "status"))

WAR_CRY = ("ability", 9, 3)
FUDDLE = ("spell", 2, 3)


def log(F, tag):
    con = F.cons[0]
    lines = [f"{tag} f{con.frames}"]
    for index, name in ((NATALIA, "natalia"), (F1.SLIME, "slime")):
        st = F1.stats(F, index)
        lines.append(f"  {name} {st:#x} +0x14 {F1.u32(F, st + 0x14):#010x} +0x22 {F1.u16(F, st + 0x22):#06x} "
                     f"+0x24 {con.read(st + 0x24, 1)[0]} +0x60 {con.read(st + 0x60, 1)[0]} "
                     f"+0x83 {con.read(st + 0x83, 1)[0]}")
    with open(os.path.join(OUT, "status.log"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def command(F, plan, tag):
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
    return BUFFS.pick(F)


def keep_slime(F, tension):
    st = F1.stats(F, F1.SLIME)
    F1.put(F, st, "<H", SLIME_HP)
    word = F1.u32(F, st + 0x14) | ASLEEP
    if tension:
        word = word & ~0x800000 | SUPER_HIGH_TENSION
        F1.put(F, st + 0x24, "<B", 4)
    F1.put(F, st + 0x14, "<I", word)
    F1.put(F, st + 0x5D, "<B", 3)
    F1.put(F, st + 0x80, "<B", 0)


def block_spells(F, index):
    st = F1.stats(F, index)
    F1.put(F, st + 0x14, "<I", F1.u32(F, st + 0x14) | SPELLS_BLOCKED)
    F1.put(F, st + 0x60, "<B", 6)
    F1.put(F, st + 0x83, "<B", 0)


def blocked(F, index):
    return F1.u32(F, F1.stats(F, index) + 0x14) & SPELLS_BLOCKED


def play(F):
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "status.log"), "w").close()
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    tail = None
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        keep_slime(F, turn == 0)
        log(F, f"round {turn} start")
        B.choose(F)
        if turn == 0:
            command(F, WAR_CRY, "r0_kheg_warcry")
            command(F, ("defend",), "")
            command(F, FUDDLE, "r0_natalia_fuddle")
            command(F, ("defend",), "")
            block_spells(F, NATALIA)
        else:
            for _ in range(4):
                command(F, ("defend",), "")
        log(F, f"round {turn} commanded")
        for n in range(0, 4000, 4):
            if B.round_over(F):
                break
            if n % 48 == 0:
                shot(F, f"r{turn:02d}")
            F.run(4)
        if tail is None and turn > 0 and not blocked(F, NATALIA):
            tail = turn
            log(F, f"spells unblocked after round {turn}")
        if tail is not None and turn > tail:
            break
    log(F, "end")
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
