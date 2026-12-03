import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
GAME_STATE = 0x020F33D8
DAY_TIMER = GAME_STATE + 0x3CC
TIME_OF_DAY = GAME_STATE + 0x3DC
GOLD = 0x020F6D48
INN = 0x02388BC0
LO, HI = 0x3B8, 0x400
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b446", "inn"))
_last = {}
_poke = {"night": False}


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "inn.log"), "a") as fh:
        fh.write(line + "\n")


def inn(F):
    return bytes(F.cons[0].read(INN + LO, HI - LO))


def watch(F, frames):
    con = F.cons[0]
    for _ in range(frames):
        if _poke["night"]:
            con.write(DAY_TIMER, struct.pack("<f", 0.0))
            con.write(TIME_OF_DAY, struct.pack("<I", 0))
        F.run(1)
        block = inn(F)
        gold = u32(F, GOLD)
        if block != _last.get("block") or gold != _last.get("gold"):
            _last["block"], _last["gold"] = block, gold
            words = " ".join(f"{LO + i:x}:{block[i:i + 4].hex()}" for i in range(0, HI - LO, 4))
            write(f"f{con.frames} gold {gold} | {words}")


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"{name}.png"))
    write(f"f{con.frames} shot {name}")


def press(F, key, wait, name=None):
    F.cons[0].set_keys([key])
    watch(F, 3)
    F.cons[0].set_keys([])
    watch(F, wait)
    if name:
        shot(F, name)


def menu_running(F):
    b = inn(F)
    return b[0x3BC - LO] == 1 and b[0x3C2 - LO] == 1


def until_menu(F, name):
    for i in range(20):
        if menu_running(F):
            break
        press(F, "A", 90, f"{name}_a{i}")
    watch(F, 30)
    shot(F, name)


def until_done(F, name):
    for i in range(20):
        press(F, "A", 90, f"{name}_a{i}")
        if inn(F)[0x3BC - LO] == 5:
            break
    for i in range(4):
        press(F, "A", 90, f"{name}_tail{i}")
    shot(F, name)


def talk(F, name):
    from dqix_flows import NPC
    F.go_npc(0, NPC["Erinn"])
    watch(F, 90)
    shot(F, name)


def play(F):
    watch(F, 30)
    talk(F, "00_talk")
    until_menu(F, "01_menu")
    press(F, "Down", 20, "02_down1")
    press(F, "Down", 20, "03_down2")
    press(F, "Up", 20, "04_up1")
    press(F, "Up", 20, "05_up2")
    press(F, "B", 60, "06_cancelled")
    until_done(F, "07_bye")
    talk(F, "10_talk")
    until_menu(F, "11_menu")
    press(F, "Down", 20, "12_on_rest")
    press(F, "A", 60, "13_rest")
    until_done(F, "14_rested")
    _poke["night"] = True
    watch(F, 30)
    shot(F, "20_night")
    talk(F, "21_talk")
    until_menu(F, "22_menu")
    press(F, "A", 60, "23_stay")
    _poke["night"] = False
    until_done(F, "24_stayed")
