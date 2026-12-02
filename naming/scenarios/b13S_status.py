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
START = B.START
KHEG, MELANIE, NATALIA, GARREK = 0, 1, 2, 3
SLIME_HP = 3000
ASLEEP = 0x10
SET = os.environ.get("B13S_SET", "1")
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b13", "S", "status"))

D, ATTACK = "defend", "attack"
ATTACKS = (0x1, 0x2)
ORDER = [0x37, 0x89, 0x68, 0xC7, 0xB0, 0x99, 0x6A, 0xC8, 0x98, 0x9D, 0xBC, 0x215, 0x20D]
DISRUPTIVE_WAVE = 0xBD
MIST_ME = 0xC8
DISPEL = [0x99, 0x9D, 0xBC, 0x98, 0x68, DISRUPTIVE_WAVE, MIST_ME, DISRUPTIVE_WAVE]
SKILLS = [0x110, 0x24, 0x33, 0x194, 0x186, 0x187, 0x231, 0x1DC, 0x1FB, 0x1FE, 0x201, 0x9A, 0xA6, 0xF3, 0xC2, 0xC6, 0xC0, 0x9E]
DONORS = {"1": ORDER, "3": DISPEL, "5": SKILLS, "6": [0xC0, 0x9E], "7": [0x212], "8": [0x24, 0x194, 0x9A, 0xA6], "10": [0xBD, 0x9A]}
COPIED = (0x00, 0x18, 0x20, 0x24)
AMOUNT = 0x30
WITH_AMOUNT = ("6",)
KABUFF = 0x2A
AIM = {"10": (KABUFF, (0x08, 0x10, 0x14))}
REST = {"1": 8, "3": 2, "5": 8, "6": 2, "7": 1, "8": 2, "10": 2}
PARALYSED, CONFUSED = (0x8, 0x5C), (0x20, 0x5E)
AILMENT = {"8": {0x24: PARALYSED, 0x194: CONFUSED}}


def lend(F, donor):
    """Give the Attack records the donor's name, effect word and messages (SET 6 also its +0x30 amount), keeping their ids and targeting."""
    source = F1.find_action(F, donor)
    for attack in ATTACKS:
        target = F1.find_action(F, attack)
        for off in COPIED + ((AMOUNT,) if SET in WITH_AMOUNT else ()):
            F1.put(F, target + off, "<I", F1.u32(F, source + off))
        if SET in AIM:
            aim, words = AIM[SET]
            for off in words:
                F1.put(F, target + off, "<I", F1.u32(F, F1.find_action(F, aim) + off))


def log(F, tag):
    con = F.cons[0]
    lines = [f"{tag} f{con.frames}"]
    for index, name in ((KHEG, "kheg"), (GARREK, "garrek"), (NATALIA, "natalia"), (MELANIE, "melanie"), (F1.SLIME, "slime")):
        st = F1.stats(F, index)
        timers = con.read(st + 0x6E, 10).hex()
        counters = con.read(st + 0x91, 10).hex()
        lines.append(f"  {name} {st:#x} +0x14 {F1.u32(F, st + 0x14):#010x} +0x18 {F1.u32(F, st + 0x18):#010x} "
                     f"+0x58 {F1.u32(F, st + 0x58):#010x} +0x6e.. {timers} +0x91.. {counters}")
    with open(os.path.join(OUT, f"set{SET}.log"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"set{SET}_f{con.frames:05d}_{tag}.png"))


def pick(F, *moves):
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    for key, rows in moves:
        B.move(F, key, rows)
    before = B.hand(F)
    B.press(F, "A")
    B.wait(F, "menu change", lambda: B.moved(before, B.hand(F)), 60, 2)
    for _ in range(40):
        found = B.hand(F)
        if found is not None:
            return found
        F.run(2)
    return None


def command(F, plan):
    """Defend (third command) or Attack (first command, then confirm the slime as target)."""
    found = pick(F, ("Down", 2)) if plan == D else pick(F)
    if found is not None and found[0] > 150:
        pick(F)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, f"set{SET}.log"), "w").close()
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    donors = DONORS[SET]
    for turn in range(len(donors) + REST[SET]):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        slime = F1.stats(F, F1.SLIME)
        F1.put(F, slime, "<H", SLIME_HP)
        F1.put(F, slime + 0x14, "<I", F1.u32(F, slime + 0x14) | ASLEEP)
        F1.put(F, slime + 0x5D, "<B", 3)
        F1.put(F, slime + 0x80, "<B", 0)
        log(F, f"round {turn} start")
        B.choose(F)
        if turn < len(donors):
            lend(F, donors[turn])
            ailment = AILMENT.get(SET, {}).get(donors[turn])
            if ailment:
                bit, timer = ailment
                F1.put(F, slime + 0x14, "<I", F1.u32(F, slime + 0x14) | bit)
                F1.put(F, slime + timer, "<B", 3)
            log(F, f"round {turn} lends {donors[turn]:#x}")
        orders = [D, D, ATTACK, D] if turn < len(donors) else [D] * 4
        for member, plan in enumerate(orders):
            try:
                command(F, plan)
            except RuntimeError:
                shot(F, f"stuck{turn:02d}m{member}")
                raise
            shot(F, f"c{turn:02d}m{member}")
        log(F, f"round {turn} commanded")
        for n in range(0, 4000, 4):
            if B.round_over(F):
                break
            if n % 48 == 0:
                shot(F, f"r{turn:02d}")
            F.run(4)
    log(F, "end")
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
