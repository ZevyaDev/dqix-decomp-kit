import os
import struct

import kitpaths

INN = 0x02388BC0
LO, HI = 0x3B8, 0x400
GAME_STATE = 0x020F33D8
DAY_TIMER = GAME_STATE + 0x3CC
TIME_OF_DAY = GAME_STATE + 0x3DC
GOLD = 0x020F6D48
WINDOW = 0x021152F4
_last = {}
OUT = {}


def out(name):
    if name not in OUT:
        OUT[name] = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b538", name))
    return OUT[name]


def write(name, line):
    os.makedirs(out(name), exist_ok=True)
    with open(os.path.join(out(name), "run.log"), "a") as fh:
        fh.write(line + "\n")


def u32(F, addr):
    return struct.unpack("<I", bytes(F.cons[0].read(addr, 4)))[0]


def f32(F, addr):
    return struct.unpack("<f", bytes(F.cons[0].read(addr, 4)))[0]


def snap(F):
    return (bytes(F.cons[0].read(INN + LO, HI - LO)), u32(F, GOLD), round(f32(F, DAY_TIMER), 2), u32(F, TIME_OF_DAY), u32(F, WINDOW + 0x998), u32(F, WINDOW + 0x9A0))


def watch(F, name, frames):
    con = F.cons[0]
    for _ in range(frames):
        F.run(1)
        cur = snap(F)
        if cur != _last.get(name):
            _last[name] = cur
            block, gold, timer, tod, is_open, message_state = cur
            words = " ".join(f"{LO + i:x}:{block[i:i + 4].hex()}" for i in range(0, HI - LO, 4))
            write(name, f"f{con.frames} gold {gold} timer {timer} tod {tod} open {is_open} msg {message_state} | {words}")


def shot(F, name, tag):
    from PIL import Image
    os.makedirs(out(name), exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(out(name), f"{tag}.png"))
    write(name, f"f{con.frames} shot {tag}")


def press(F, name, key, wait, tag=None):
    F.cons[0].set_keys([key])
    watch(F, name, 3)
    F.cons[0].set_keys([])
    watch(F, name, wait)
    if tag:
        shot(F, name, tag)


def state(F):
    return bytes(F.cons[0].read(INN + 0x3BC, 1))[0]


def menu_open(F):
    b = bytes(F.cons[0].read(INN + 0x3B8, 0x10))
    return b[4] == 1 and b[0xA] == 1


def talk(F, name, tag):
    from dqix_flows import NPC
    F.go_npc(0, NPC["Erinn"])
    watch(F, name, 90)
    shot(F, name, tag)


def until_menu(F, name, tag):
    for i in range(20):
        if menu_open(F):
            break
        press(F, name, "A", 90, f"{tag}_a{i}")
    watch(F, name, 30)
    shot(F, name, tag)


def until_done(F, name, tag):
    for i in range(20):
        press(F, name, "A", 90, f"{tag}_a{i}")
        if state(F) == 5:
            break
    for i in range(4):
        press(F, name, "A", 90, f"{tag}_tail{i}")
    shot(F, name, tag)


def choose(F, name, downs, tag):
    for i in range(downs):
        press(F, name, "Down", 20, f"{tag}_down{i + 1}")
    press(F, name, "A", 60, f"{tag}_chosen")
