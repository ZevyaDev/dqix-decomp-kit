"""Krak Pot Alchenomicon: open the Items list (as C5_krakpot does), then press Select to switch the list's
sort between By Type and By Name, pressing Left after each switch, then open the
unfiltered list (All) and press Left, and back out. Shots of each step go to
SP/names/C5/kraksort/shots."""
import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "C5", "kraksort", "shots"))


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    px = bytes(F.cons[0].screen())
    path = os.path.join(OUT, f"sort_f{F.cons[0].frames}_{name}.png")
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(path)


def press(F, key, wait, name=None):
    F.hold(0, [key], 3)
    F.run(wait)
    if name:
        shot(F, name)


def play(F):
    F.run(30)
    F.move_to(0, tz=9.12)
    F.move_to(0, tx=1.74)
    F.align(0, tx=1.74)
    F.move_to(0, tz=7.92)
    F.hold(0, ["Up"], 2)
    F.run(4)
    for n in range(5):
        press(F, "A", 90, f"talk{n}")
    for n in range(4):
        press(F, "Down", 20, f"down{n}")
    press(F, "A", 90, "list_by_type")
    press(F, "Select", 120, "select1")
    press(F, "Left", 90, "select1_left")
    press(F, "Select", 120, "select2")
    press(F, "Left", 90, "select2_left")
    press(F, "B", 90, "categories")
    for n in range(4):
        press(F, "Up", 20, f"up{n}")
    press(F, "A", 120, "all_list")
    press(F, "Left", 90, "all_left")
    for n in range(10):
        press(F, "B", 60, f"back{n}")
    F.run(120)
