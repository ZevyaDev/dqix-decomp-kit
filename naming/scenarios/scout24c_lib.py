import importlib.util
import os
import struct


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
PAGES = {0: {"abil": 15, "spell": 2}, 1: {"abil": 12}, 2: {"abil": 12, "spell": 3}, 3: {"abil": 11, "spell": 5}}
OBJECTS = 0x020F33D8 + 8


def abil(page, row, target=0):
    return ("abil", page, row, target)


def spell(page, row, target=0):
    return ("spell", page, row, target)


def shot(F, tag):
    out = os.environ.get("SCOUT24C_SHOTS")
    if not out:
        return
    from PIL import Image
    Image.frombuffer("RGBA", (256, 384), bytes(F.cons[0].screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(out, f"f{F.cons[0].frames:06d}_{tag}.png"))


def key(F, name, frames=20):
    B.press(F, name)
    F.run(frames)


def defend(F):
    key(F, "Down")
    key(F, "Down")
    key(F, "A", 40)


def command(F, member, what, cursor):
    if what is None:
        defend(F)
        return
    if what == "attack":
        key(F, "A", 30)
        after = B.hand(F)
        if after is not None and after[0] > 120:
            key(F, "A", 40)
        return
    kind, page, row, target = what
    key(F, "Right" if kind == "abil" else "Down")
    key(F, "A", 30)
    at_page, at_row = cursor.get((member, kind), (0, 0))
    ahead = (page - at_page) % PAGES[member][kind]
    back = PAGES[member][kind] - ahead
    for _ in range(min(ahead, back)):
        key(F, "Right" if ahead <= back else "Left")
    for _ in range(abs(row - at_row)):
        key(F, "Down" if row > at_row else "Up")
    cursor[(member, kind)] = (page, row)
    shot(F, f"m{member}")
    before = B.hand(F)
    key(F, "A", 40)
    after = B.hand(F)
    if after is None:
        return
    if not B.moved(before, after):
        key(F, "B", 30)
        key(F, "Left" if kind == "abil" else "Up")
        defend(F)
    elif after[0] > 120:
        for _ in range(target):
            key(F, "Down")
        key(F, "A", 40)


def menu(F, limit=6000):
    for number in range(limit // 4):
        if B.finished(F):
            return False
        if B.hand(F) is not None:
            F.run(30)
            return B.hand(F) is not None
        if number % 30 == 29:
            F.hold(0, ["A"], 3)
        F.run(4)
    return False


def round_of(F, picks, cursor):
    if not menu(F):
        shot(F, "nomenu")
        return False
    shot(F, "menu")
    key(F, "A", 40)
    for _ in range(6):
        where = B.hand(F)
        if where is None:
            break
        member = round((where[1] - 213) / 40)
        if not 0 <= member <= 3:
            key(F, "B", 30)
            continue
        command(F, member, picks[member], cursor)
    F.run(30)
    return True


def touch_slime(F):
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)


def leave(F):
    shot(F, "leave")
    for _ in range(60):
        if B.byte(F, B.BATTLE) == 0:
            break
        F.hold(0, ["A"], 3)
        F.run(40)
    F.run(120)


def species(F):
    found = []
    for index in range(0xC0, 0xC8):
        obj = struct.unpack("<I", bytes(F.cons[0].read(OBJECTS + index * 4, 4)))[0]
        if not 0x02000000 <= obj < 0x02400000:
            continue
        data = struct.unpack("<I", bytes(F.cons[0].read(obj + 0x144, 4)))[0]
        if not 0x02000000 <= data < 0x02400000:
            continue
        name, _, number, flags = struct.unpack("<IIHH", bytes(F.cons[0].read(data, 12)))
        text = bytes(F.cons[0].read(name, 32)).split(bytes(1))[0].decode("latin-1")
        found.append((text, number, (flags >> 7) & 15, (flags >> 12) & 1))
    return found
