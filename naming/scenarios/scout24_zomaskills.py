import importlib.util
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
G = load("grotto")
START = G.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "scout24", "zomaskills"))
PAGES = {0: {"abil": 15, "spell": 2}, 1: {"abil": 12}, 2: {"abil": 12, "spell": 3}, 3: {"abil": 11, "spell": 5}}


def a(page, row):
    return ("abil", page, row)


def s(page, row):
    return ("spell", page, row)


ROUNDS = [
    [a(5, 0), a(1, 1), a(0, 0), a(0, 0)],
    [a(12, 0), a(1, 2), a(0, 1), a(0, 1)],
    [a(9, 1), a(2, 0), a(0, 2), a(0, 2)],
    [a(12, 1), a(6, 0), a(0, 3), a(0, 3)],
    [a(13, 2), a(6, 1), a(7, 0), a(1, 0)],
    [a(14, 2), a(6, 2), a(6, 3), s(2, 0)],
    [None, a(8, 1), a(7, 2), s(2, 1)],
    [a(6, 3), a(8, 2), a(6, 1), s(2, 3)],
    [None, a(9, 0), a(7, 3), s(1, 3)],
    [a(10, 2), a(5, 3), None, s(3, 3)],
]


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"{tag}.png"))


def key(F, name, frames=20):
    B.press(F, name)
    F.run(frames)


def defend(F):
    key(F, "Down")
    key(F, "Down")
    key(F, "A", 40)


def command(F, member, what, cursor, tag):
    if what is None:
        defend(F)
        return
    kind, page, row = what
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
    shot(F, tag)
    before = B.hand(F)
    key(F, "A", 40)
    after = B.hand(F)
    if after is None:
        return
    if not B.moved(before, after):
        print("greyed", tag, flush=True)
        key(F, "B", 30)
        key(F, "Left" if kind == "abil" else "Up")
        defend(F)
    elif after[0] > 120:
        key(F, "A", 40)


def round_of(F, number, picks, cursor):
    B.wait(F, "menu", lambda: B.round_over(F), 6000)
    if B.finished(F):
        return False
    F.run(30)
    shot(F, f"r{number}")
    key(F, "A", 40)
    for _ in range(6):
        where = B.hand(F)
        if where is None:
            break
        member = round((where[1] - 213) / 40)
        if not 0 <= member <= 3:
            print("lost", number, where, flush=True)
            shot(F, f"lost{number}")
            key(F, "B", 30)
            continue
        command(F, member, picks[member], cursor, f"r{number}_m{member}")
    F.run(30)
    return True


def play(F):
    G.play(F)
    cursor = {}
    for number, picks in enumerate(ROUNDS):
        if not round_of(F, number, picks, cursor):
            break
        print("round", number, F.cons[0].frames, flush=True)
    B.wait(F, "menu", lambda: B.round_over(F), 6000)
    shot(F, "end")
