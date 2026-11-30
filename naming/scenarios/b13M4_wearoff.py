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
SLIME_HP = 3000
ASLEEP = 0x10
PARALYSIS_BIT = 0x8
ALMA_MATER_BIT = 0x400000
ALMA_MATER = ("ability", 9, 0)
ROUNDS = 20
ATTACK_ROUNDS = 10
CAPTURE_FRAMES = 900
OUT = os.path.join(kitpaths.SP, "names", "b13", "M4")
WATCH = ((NATALIA, PARALYSIS_BIT, "paralysis"), (KHEG, ALMA_MATER_BIT, "almamater"))


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def put(F, addr, fmt, value):
    F.cons[0].write(addr, struct.pack(fmt, value))


def stats(F, index):
    return u32(F, u32(F, GAME_STATE + 8 + 4 * index) + 0x138)


def run_dir():
    base = os.path.join(OUT, "wearoff")
    if not os.path.exists(base):
        return base
    n = 2
    while os.path.exists(f"{base}.r{n}"):
        n += 1
    return f"{base}.r{n}"


class Log:
    def __init__(self):
        self.dir = run_dir()
        os.makedirs(self.dir)
        self.path = os.path.join(self.dir, "wearoff.log")

    def line(self, text):
        with open(self.path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(text + "\n")

    def status(self, F, tag):
        con = F.cons[0]
        parts = []
        for index in (KHEG, NATALIA, SLIME):
            st = stats(F, index)
            raw = con.read(st + 0x5C, 0x30)
            parts.append(f"{index:#x} stats {st:#x} +14 {u32(F, st + 0x14):#x} "
                         f"+5c {raw[0]} +67 {raw[0x67 - 0x5C]} +7f {raw[0x7F - 0x5C]} +8a {raw[0x8A - 0x5C]}")
        self.line(f"{tag} f{con.frames} " + " | ".join(parts))

    def shot(self, F, name):
        from PIL import Image
        px = bytes(F.cons[0].screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.dir, f"f{F.cons[0].frames:05d}_{name}.png"))


class Watch:
    def __init__(self, F, log):
        self.F, self.log = F, log
        self.had = {name: False for _, _, name in WATCH}
        self.until = {}

    def on(self, name):
        return self.had[name]

    def step(self):
        F = self.F
        frame = F.cons[0].frames
        for index, bit, name in WATCH:
            on = bool(u32(F, stats(F, index) + 0x14) & bit)
            if on and not self.had[name]:
                self.log.line(f"f{frame} {name} bit {bit:#x} set on member {index}")
            if self.had[name] and not on:
                self.until[name] = frame + CAPTURE_FRAMES
                self.log.line(f"f{frame} {name} bit {bit:#x} cleared on member {index}")
            self.had[name] = on
        for name, end in list(self.until.items()):
            if frame > end:
                del self.until[name]
            elif frame % 30 < 4:
                self.log.shot(F, name)


def keep_slime_asleep(F):
    slime = stats(F, SLIME)
    put(F, slime, "<H", SLIME_HP)
    put(F, slime + 0x14, "<I", u32(F, slime + 0x14) | ASLEEP)
    put(F, slime + 0x5D, "<B", 3)
    put(F, slime + 0x80, "<B", 0)


def paralyse(F, index):
    st = stats(F, index)
    put(F, st + 0x14, "<I", u32(F, st + 0x14) | PARALYSIS_BIT)
    put(F, st + 0x5C, "<B", 3)
    put(F, st + 0x7F, "<B", 0)


def pick(F, *moves):
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    for key, rows in moves:
        if key == "page":
            B.press(F, "Right")
            F.run(15)
        else:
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


def cast_alma_mater(F):
    pick(F, ("Right", 1))
    found = pick(F, *([("page", 0)] * (ALMA_MATER[1] - 1)), ("Down", ALMA_MATER[2]))
    if found is not None and found[0] > 150:
        pick(F)


def rest_defend(F):
    while True:
        for _ in range(20):
            if B.hand(F) is not None:
                break
            F.run(4)
        else:
            return
        B.choose(F, ("Down", 2), last=True)


def wait_round(F, watch, tag):
    for _ in range(0, 4000, 4):
        if B.round_over(F) and not watch.until:
            return
        F.run(4)
        watch.step()
    raise RuntimeError(f"b13M4_wearoff: no end of {tag} after 4000 frames")


def play(F):
    log = Log()
    watch = Watch(F, log)
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    cast = 0
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        keep_slime_asleep(F)
        watch.step()
        log.status(F, f"round {turn} start")
        B.choose(F)
        if not watch.on("almamater") and cast < 3:
            cast_alma_mater(F)
            cast += 1
        rest_defend(F)
        if turn == 0:
            paralyse(F, NATALIA)
        log.status(F, f"round {turn} commanded")
        wait_round(F, watch, f"round {turn}")
        if cast and not any(watch.had.values()) and not watch.until:
            break
    log.status(F, "watch over")
    for turn in range(ATTACK_ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        B.choose(F)
        while True:
            for _ in range(20):
                if B.hand(F) is not None:
                    break
                F.run(4)
            else:
                break
            B.choose(F, last=True)
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
    log.status(F, "end")
