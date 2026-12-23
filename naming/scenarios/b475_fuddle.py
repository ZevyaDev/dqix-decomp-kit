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
START = B.START
WEAPONS = {"moth": 36, "needle": 38, "breaker": 42, "fuddle": 70}
CASE = "fuddle"
EQUIP_ROW = {"moth": 1, "needle": 1, "breaker": 1, "fuddle": 2}[CASE]
MEMBER = {1: F1.GARREK, 2: F1.NATALIA}[EQUIP_ROW]
ROUNDS = int(os.environ.get("B475_ROUNDS", "12"))
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b475", CASE))
RESOURCES_SLOT = 0x021D82E4
CELL = 0x3DBB
SLIME_HP = 3000
ASLEEP = 0x10
D, ATTACK = "defend", "attack"


def u32(F, addr):
    return struct.unpack("<I", bytes(F.cons[0].read(addr, 4)))[0]


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def write_log(F, line):
    with open(os.path.join(OUT, "run.log"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(f"f{F.cons[0].frames} {line}\n")


def tap(F, key, wait, tag=None):
    F.hold(0, [key], 3)
    F.run(wait)
    if tag:
        shot(F, tag)


def grid_cell(F):
    menu = u32(F, u32(F, u32(F, RESOURCES_SLOT) + 0x36FC + 0xC) + 0x1C)
    cell, _, page = bytes(F.cons[0].read(u32(F, menu) + CELL, 3))
    return (cell - 8) // 4, page * 4 + (cell - 8) % 4


def step(F, key):
    here = grid_cell(F)
    tap(F, key, 4)
    for _ in range(30):
        if grid_cell(F) != here:
            break
        F.run(4)
    F.run(8)


def goto(F, target):
    row, column = (target % 16) // 4, (target // 16) * 4 + target % 4
    for _ in range(120):
        here = grid_cell(F)
        if here == (row, column):
            return
        if here[0] != row:
            step(F, "Down" if here[0] < row else "Up")
        else:
            step(F, "Right" if here[1] < column else "Left")
    raise RuntimeError(f"b475_weapon: grid cell {target} not reached")


def equip(F):
    F.run(20)
    tap(F, "X", 60)
    tap(F, "Down", 20)
    tap(F, "A", 120)
    for _ in range(EQUIP_ROW):
        tap(F, "Down", 20)
    tap(F, "A", 500, "equip_screen")
    tap(F, "A", 120)
    tap(F, "Down", 60)
    goto(F, WEAPONS[CASE])
    F.run(30)
    shot(F, "picked")
    tap(F, "A", 60, "choices")
    tap(F, "A", 120, "equipped")
    for n in range(6):
        tap(F, "B", 90, f"back{n}")


def place(F, index):
    obj = F1.obj(F, index)
    x, _, z = struct.unpack("<iii", bytes(F.cons[0].read(obj + 0x44, 12)))
    return x / 4096, z / 4096


def approach(F):
    for _ in range(600):
        if B.byte(F, B.BATTLE):
            return
        here = place(F, F1.KHEG)
        monsters = [place(F, i) for i in range(0x70, 0x7C)
                    if F1.obj(F, i) and F1.u16(F, F1.obj(F, i) + 2) != 0xFFFF]
        tx, tz = min(monsters, key=lambda m: (m[0] - here[0]) ** 2 + (m[1] - here[1]) ** 2)
        keys = []
        if abs(tx - here[0]) > 0.3:
            keys.append("Right" if tx > here[0] else "Left")
        if abs(tz - here[1]) > 0.3:
            keys.append("Down" if tz > here[1] else "Up")
        F.hold(0, keys or ["Left"], 4)


def member_log(F, tag):
    data = u32(F, F1.obj(F, MEMBER) + 0x150)
    weapon = struct.unpack("<h", bytes(F.cons[0].read(data + 0x2AC, 2)))[0]
    write_log(F, f"{tag}: member {MEMBER} data {data:#x} +0x2ac {weapon} +0x2f4 {u32(F, data + 0x2F4):#010x} "
                 f"+0x2f8 {u32(F, data + 0x2F8):#010x}")


def slime_log(F, tag):
    st = F1.stats(F, F1.SLIME)
    con = F.cons[0]
    write_log(F, f"{tag}: slime {st:#x} hp {struct.unpack('<H', bytes(con.read(st, 2)))[0]} "
                 f"+0x14 {u32(F, st + 0x14):#010x} +0x22 {struct.unpack('<H', bytes(con.read(st + 0x22, 2)))[0]:#06x} "
                 f"+0x24 {con.read(st + 0x24, 1)[0]} +0x46.. {bytes(con.read(st + 0x46, 11)).hex()} "
                 f"+0x58 {u32(F, st + 0x58):#010x} +0x5c.. {bytes(con.read(st + 0x5C, 8)).hex()}")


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
    found = pick(F, ("Down", 2)) if plan == D else pick(F)
    if found is not None and found[0] > 150:
        pick(F)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "run.log"), "w").close()
    member_log(F, "start")
    equip(F)
    member_log(F, "equipped")
    approach(F)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        slime = F1.stats(F, F1.SLIME)
        F1.put(F, slime, "<H", SLIME_HP)
        F1.put(F, slime + 4, "<H", SLIME_HP)
        F1.put(F, slime + 0x14, "<I", F1.u32(F, slime + 0x14) | ASLEEP)
        F1.put(F, slime + 0x5D, "<B", 3)
        F1.put(F, slime + 0x80, "<B", 0)
        slime_log(F, f"round {turn} start")
        member_log(F, f"round {turn} start")
        B.choose(F)
        orders = [D] * 4
        orders[MEMBER] = ATTACK
        for member, plan in enumerate(orders):
            command(F, plan)
        slime_log(F, f"round {turn} commanded")
        for n in range(0, 4000, 4):
            if B.round_over(F):
                break
            if n % 48 == 0:
                shot(F, f"r{turn:02d}")
            F.run(4)
        slime_log(F, f"round {turn} end")
    slime_log(F, "end")
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
