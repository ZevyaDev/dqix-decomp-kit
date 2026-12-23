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
CHURCH = 0x02388B9C
GOLD = 0x020F6D48
ZONE = 0x020FB3F0
NAMES = ["Kheg", "Melanie", "Natalia", "Garrek"]
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b532", "church_revive"))
_last = {}


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def zone(F):
    return struct.unpack("<H", F.cons[0].read(ZONE, 2))[0]


def member(F, index):
    obj = u32(F, GAME_STATE + 8 + 4 * index)
    return u32(F, u32(F, obj + 0x138) + 0x14), u32(F, u32(F, obj + 0x130)), u32(F, obj + 0x18C)


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "a") as fh:
        fh.write(line + "\n")


def watch(F, frames):
    con = F.cons[0]
    for _ in range(frames):
        F.run(1)
        if zone(F) != 109:
            continue
        block = bytes(con.read(CHURCH + 0x570, 0x50))
        gold = u32(F, GOLD)
        if block != _last.get("block") or gold != _last.get("gold"):
            _last["block"], _last["gold"] = block, gold
            write(f"f{con.frames} gold {gold} | " + " ".join(
                f"{0x570 + i:x}:{block[i:i + 4].hex()}" for i in range(0, 0x50, 4)))


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"{name}.png"))
    write(f"f{con.frames} shot {name} gold {u32(F, GOLD)} " + ", ".join(
        f"{NAMES[i]} stats flags {member(F, i)[0]:#x} record flags {member(F, i)[1]:#x} object +0x18c {member(F, i)[2]:#x}"
        for i in range(4)))


def press(F, key, wait, name=None):
    F.cons[0].set_keys([key])
    watch(F, 3)
    F.cons[0].set_keys([])
    watch(F, wait)
    if name:
        shot(F, name)


def block(F):
    raw = F.cons[0].read(CHURCH + 0x580, 0x30)
    return {"step": raw[0], "mstep": raw[1], "svc": raw[4], "member": raw[5] - 256 if raw[5] > 127 else raw[5],
            "state": raw[8], "flags": raw[0x1f]}


def service_ready(F):
    b = block(F)
    return b["state"] == 2 and b["step"] == 1 and b["mstep"] == 1 and b["flags"] & 1


def member_ready(F):
    b = block(F)
    return b["state"] in (5, 6, 7) and b["step"] == 2 and b["mstep"] == 1 and b["flags"] & 1


def yesno_ready(F):
    b = block(F)
    return b["step"] == 3 and b["mstep"] == 1 and b["flags"] & 1


def advance(F, cond, name, limit=12):
    for k in range(limit):
        for w in range(120):
            if cond(F):
                break
            watch(F, 1)
            if w % 40 == 39:
                shot(F, f"{name}_wait{k}_{w // 40}")
        if cond(F):
            F.run(20)
            shot(F, name)
            return
        press(F, "A", 10, f"{name}_press{k}")
    raise RuntimeError(f"church: {name} not reached")


def to_service(F, svc):
    while block(F)["svc"] != svc:
        press(F, "Down" if block(F)["svc"] < svc else "Up", 15)
    shot(F, f"svc{svc}")


def play_church(F):
    watch(F, 5)
    press(F, "A", 30)
    advance(F, service_ready, "service_menu")
    to_service(F, 2)
    press(F, "A", 30)
    advance(F, member_ready, "resurrection_members")
    press(F, "Down", 20, "on_garrek")
    press(F, "A", 30)
    advance(F, service_ready, "garrek_done")
    press(F, "A", 30)
    advance(F, member_ready, "cancel_members")
    press(F, "B", 30)
    advance(F, service_ready, "cancel_done")
    press(F, "A", 30)
    advance(F, member_ready, "decline_members")
    press(F, "A", 30)
    advance(F, yesno_ready, "decline_yesno")
    press(F, "B", 30)
    advance(F, service_ready, "decline_done")
    press(F, "A", 30)
    advance(F, member_ready, "no_members")
    press(F, "A", 30)
    advance(F, yesno_ready, "no_yesno")
    press(F, "Down", 20, "no_down")
    press(F, "A", 30)
    advance(F, service_ready, "no_done")
    press(F, "A", 30)
    advance(F, member_ready, "yes_members")
    press(F, "A", 30)
    advance(F, yesno_ready, "yes_yesno")
    press(F, "A", 30)
    advance(F, service_ready, "yes_done")
    to_service(F, 3)
    press(F, "A", 30)
    advance(F, member_ready, "purification_members")
    press(F, "A", 30)
    advance(F, service_ready, "purification_done")
    to_service(F, 4)
    press(F, "A", 30)
    advance(F, member_ready, "benediction_members")
    press(F, "B", 30)
    advance(F, service_ready, "benediction_cancel_done")
    press(F, "A", 30)
    advance(F, member_ready, "benediction_members2")
    press(F, "A", 30)
    advance(F, service_ready, "benediction_done")
    dump_member(F, 0)


def dump_member(F, index):
    obj = u32(F, GAME_STATE + 8 + 4 * index)
    data = u32(F, obj + 0x150)
    vocation = u32(F, data + 0x950)
    levels = struct.unpack("<12H", F.cons[0].read(data + 0x16c, 24))
    equipped = struct.unpack("<11h", F.cons[0].read(data + 0x488, 22))
    write(f"member {NAMES[index]} object {obj:#x} data {data:#x} vocation {vocation} levels {levels} equipped {equipped}")
    for slot in range(11):
        rec = bytes(F.cons[0].read(data + 0x194 + slot * 0x20, 0x20))
        write(f"member {NAMES[index]} slot {slot} +0x8 {rec[8:12].hex()} +0x18 {rec[0x18:0x1a].hex()}")


def play(F):
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    B.choose(F)
    B.choose(F, ("Down", 1))
    B.choose(F, ("page", 0), ("Down", 2))
    for m in range(3):
        B.choose(F, ("Down", 2), last=m == 2)
    B.wait(F, "round", lambda: B.round_over(F), 4000)
    for turn in range(6):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        B.attack_turn(F)
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
    B.wait(F, "field", lambda: B.byte(F, B.BATTLE) == 0, 600)
    F.run(120)
    shot(F, "field")
    F.hold(0, ["Right"], 180)
    F.hold(0, ["Up"], 180)
    F.move_to(0, tx=-39.5)
    start = zone(F)
    for _ in range(30):
        F.hold(0, ["Up"], 30)
        if zone(F) != start:
            break
    F.run(400)
    F.walk(0, ["Up"], lambda p: p[1] < 36.0)
    F.align(0, tx=1.7)
    F.walk(0, ["Up"], lambda p: p[1] < 12.6)
    F.walk(0, ["Right"], lambda p: p[0] > 10.6)
    F.align(0, tx=10.9)
    F.walk(0, ["Up"], lambda p: p[1] < 2.0)
    F.walk(0, ["Right"], lambda p: p[0] > 14.8)
    start = zone(F)
    for _ in range(12):
        F.hold(0, ["Up"], 30)
        if zone(F) != start:
            break
    F.run(300)
    F.walk(0, ["Up"], max_steps=40)
    shot(F, "at_priest")
    dump_member(F, 0)
    play_church(F)
