import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
GOLD = 0x020F6D48
CHURCH = 0x02388B9C
NATALIA, GARREK = 2, 3
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b445", "church"))
_last = {}


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def status(F, index):
    return u32(F, u32(F, GAME_STATE + 8 + 4 * index) + 0x130)


def mark(F, index, bits, hp=None):
    s = status(F, index)
    F.cons[0].write(s, struct.pack("<I", u32(F, s) | bits))
    if hp is not None:
        F.cons[0].write(s + 4, struct.pack("<H", hp))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "church.log"), "a") as fh:
        fh.write(line + "\n")


def watch(F, frames):
    con = F.cons[0]
    for _ in range(frames):
        F.run(1)
        block = bytes(con.read(CHURCH + 0x570, 0x50))
        gold = u32(F, GOLD)
        if block != _last.get("block") or gold != _last.get("gold"):
            _last["block"], _last["gold"] = block, gold
            words = " ".join(f"{0x570 + i:x}:{block[i:i + 4].hex()}" for i in range(0, 0x50, 4))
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


def play(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    mark(F, GARREK, 1 | 4, 0)
    mark(F, NATALIA, 2)
    watch(F, 1)
    shot(F, "00_marked")
    for i in range(3):
        press(F, "A", 90, f"01_talk{i}")
    watch(F, 90)
    shot(F, "02_menu")
    press(F, "B", 60, "03_menu_cancelled")
    for i in range(2):
        press(F, "A", 90, f"04_bye{i}")
    watch(F, 60)
    shot(F, "05_left")
    press(F, "A", 90, "06_talk")
    watch(F, 90)
    shot(F, "07_menu")
    press(F, "Down", 15)
    press(F, "Down", 15, "08_on_resurrection")
    press(F, "A", 90, "09_on_whom")
    press(F, "B", 90, "10_member_cancelled")
    press(F, "A", 90, "11_after_cancel")
    press(F, "Down", 15, "12_on_purification")
    press(F, "A", 90, "13_on_whom")
    press(F, "Down", 15)
    press(F, "Down", 15, "14_on_natalia")
    press(F, "A", 120, "15_price")
    press(F, "A", 120, "16_paid")
    until_menu(F, "17_menu")
    press(F, "Down", 15, "18_on_benediction")
    press(F, "A", 90, "19_on_whom")
    press(F, "Down", 15, "20_on_garrek")
    press(F, "A", 120, "21_price")
    F.cons[0].write(GOLD, struct.pack("<I", 100))
    watch(F, 2)
    shot(F, "22_gold_poked")
    press(F, "A", 120, "23_not_enough")
    until_menu(F, "24_menu")
    press(F, "B", 60, "25_menu_cancelled")
    for i in range(2):
        press(F, "A", 90, f"26_bye{i}")
    watch(F, 60)
    shot(F, "27_end")


def until_menu(F, name):
    for _ in range(30):
        watch(F, 30)
        church = bytes(F.cons[0].read(CHURCH + 0x580, 0x10))
        if church[8] == 2 and church[1] == 1:
            break
        press(F, "A", 30)
    shot(F, name)
