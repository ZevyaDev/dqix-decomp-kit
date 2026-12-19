import os
import re
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/grotto.mst"}
ZONE = 0x020FB3F0
BATTLE = 0x02114E04
PHASE = 0x02114E06
IN_BATTLE = 0x22
WON = 6
FIELD = 20002
LEGACY = (41101, 41505)
HAND = [re.compile(re.escape(bgr)) for bgr in (b"\x49\xf3\xfb", b"\x28\xcb\xfb", b"\x08\xba\xfb")]
BOTTOM = 256 * 192 * 4
ROUNDS = 24
PICKS = [(0, ["Up", "Up"]), (1, ["Up"]), (2, ["Left", "Up", "Up"])]
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b523", "zoma"))


def byte(F, addr):
    return F.cons[0].read(addr, 1)[0]


def zone(F):
    return struct.unpack("<H", F.cons[0].read(ZONE, 2))[0]


def battle_scene(F):
    return byte(F, BATTLE + 1) == IN_BATTLE


def hand(F):
    raw = bytes(F.cons[0].screen())[BOTTOM:]
    pts = [m.start() // 4 for p in HAND for m in p.finditer(raw) if m.start() % 4 == 0]
    if len(pts) < 5:
        return None
    return sum(i % 256 for i in pts) / len(pts), 192 + sum(i // 256 for i in pts) / len(pts)


def moved(a, b):
    return a is None or b is None or abs(a[0] - b[0]) >= 10 or abs(a[1] - b[1]) >= 2


def wait(F, what, cond, limit, step=4):
    for _ in range(0, limit, step):
        if cond():
            return
        F.run(step)
    if not cond():
        raise RuntimeError(f"{what} not seen after {limit} frames")


def press(F, key):
    F.hold(0, [key], 3)


def finished(F):
    return byte(F, BATTLE) == 0 or byte(F, PHASE) == WON


def round_over(F):
    return finished(F) or hand(F) is not None


def move(F, key, rows):
    for _ in range(rows):
        before = hand(F)
        press(F, key)
        wait(F, f"cursor move on {key}", lambda: moved(before, hand(F)), 30, 2)
        F.run(4)


def log(F, tag):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "a") as fh:
        fh.writelines([f"f{con.frames} {tag}\n"])
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{tag}.png"))


def keys(F, names):
    for i, key in enumerate(names):
        press(F, key)
        F.run(40)
        log(F, f"k{i}_{key}")


def confirm(F, rows):
    wait(F, "menu", lambda: hand(F) is not None, 900)
    move(F, "Down", rows)
    before = hand(F)
    press(F, "A")
    wait(F, "menu change", lambda: moved(before, hand(F)), 60, 2)
    for _ in range(40):
        found = hand(F)
        if found is not None:
            return found
        F.run(2)
    return None


def to_zoma(F):
    if zone(F) != FIELD:
        raise RuntimeError(f"start zone {zone(F)}, not Western Stornway")
    F.run(60)
    F.hold(0, ["Up"], 40)
    F.hold(0, ["A"], 4)
    wait(F, "Zoma's grotto", lambda: LEGACY[0] <= zone(F) <= LEGACY[1], 400, 10)
    F.run(300)
    last = None
    for _ in range(80):
        F.hold(0, ["Up"], 6)
        z = F.pos(0)[1]
        if last is not None and abs(z - last) < 0.02:
            break
        last = z
    for _ in range(12):
        if battle_scene(F):
            break
        F.hold(0, ["A"], 4)
        F.run(86)
    wait(F, "the Zoma battle", lambda: battle_scene(F), 600, 10)
    F.run(600)


def play(F):
    to_zoma(F)
    wait(F, "menu", lambda: hand(F) is not None, 900)
    F.run(30)
    log(F, "menu0")
    keys(F, ["Down", "Down", "Down", "A", "A"])
    for member, moves in PICKS:
        for _ in range(member):
            keys(F, ["Down"])
        keys(F, ["A"] + moves + ["A"])
        for _ in range(member):
            keys(F, ["Up"])
    keys(F, ["B", "B", "Up", "Up", "Up"])
    for turn in range(ROUNDS):
        wait(F, "round", lambda: round_over(F), 4000)
        if finished(F):
            break
        if turn:
            wait(F, "menu", lambda: hand(F) is not None, 900)
        wait(F, "menu", lambda: hand(F) is not None, 900)
        before = hand(F)
        press(F, "A")
        wait(F, "menu change", lambda: moved(before, hand(F)), 60, 2)
        wait(F, "next menu", lambda: hand(F) is not None, 120, 2)
        found = confirm(F, 2)
        if found is not None and found[0] > 150:
            before = hand(F)
            press(F, "A")
            wait(F, "menu change", lambda: moved(before, hand(F)), 60, 2)
            for _ in range(40):
                if hand(F) is not None:
                    break
                F.run(2)
        log(F, f"round{turn}")
    for _ in range(4000 // 4):
        if round_over(F):
            break
        F.run(4)
