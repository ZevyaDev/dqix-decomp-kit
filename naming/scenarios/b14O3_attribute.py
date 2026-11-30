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
WARCRY = load("b14O3_warcry")
START = B.START
KHEG, MELANIE, NATALIA, GARREK = 0, 1, 2, 3
SLIME_HP = 3000
ROUNDS = 3
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "O3", "attribute"))

SETS = {
    "status": [
        [("defend",), ("defend",), ("spell", 1, 0), ("defend",)],
        [("defend",), ("defend",), ("spell", 1, 1), ("defend",)],
        [("defend",), ("defend",), ("spell", 1, 2), ("defend",)],
    ],
    "whack": [
        [("defend",), ("defend",), ("defend",), ("spell", 3, 0)],
        [("defend",), ("defend",), ("defend",), ("spell", 1, 3)],
        [("defend",), ("defend",), ("defend",), ("defend",)],
    ],
    "gale": [[("defend",), ("defend",), ("ability", 11, 3), ("defend",)], [("defend",)] * 4],
    "funereal": [[("defend",), ("defend",), ("ability", 12, 0), ("defend",)], [("defend",)] * 4],
    "life": [[("defend",), ("defend",), ("ability", 12, 1), ("defend",)], [("defend",)] * 4],
}
PLANS = SETS[os.environ.get("B14O3_ATTRIBUTE", "whack")]


def log(F, tag):
    con = F.cons[0]
    lines = [f"{tag} f{con.frames}"]
    for index, name in ((KHEG, "kheg"), (GARREK, "garrek"), (NATALIA, "natalia"), (MELANIE, "melanie"),
                        (F1.SLIME, "slime")):
        st = F1.stats(F, index)
        lines.append(f"  {name} {st:#x} hp {F1.u16(F, st)} +0x18 {F1.u32(F, st + 0x18):#010x} "
                     f"+0x22 {F1.u16(F, st + 0x22):#06x} +0x3e.. {' '.join(str(b) for b in con.read(st + 0x3E, 21))}")
    with open(os.path.join(OUT, "attribute.log"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def command(F, plan, tag, last):
    if plan[0] == "attack":
        before = B.hand(F)
        B.press(F, "A")
        B.wait(F, "menu change", lambda: B.moved(before, B.hand(F)), 60, 2)
        if not last:
            B.wait(F, "next menu", lambda: B.hand(F) is not None, 120, 2)
        return
    if plan[0] == "defend" and last:
        B.move(F, "Down", 2)
        B.press(F, "A")
        return
    WARCRY.OUT = OUT
    found = WARCRY.command(F, plan, tag)
    if found is not None and found[0] > 150:
        if last:
            B.press(F, "A")
        else:
            WARCRY.BUFFS.pick(F)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "attribute.log"), "w").close()
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for turn in range(len(PLANS)):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        F1.put(F, F1.stats(F, F1.SLIME), "<H", SLIME_HP)
        log(F, f"round {turn} start")
        B.choose(F)
        for i, plan in enumerate(PLANS[turn]):
            B.wait(F, "member menu", lambda: B.hand(F) is not None, 900)
            command(F, plan, f"r{turn}_m{i}", i == 3)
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
