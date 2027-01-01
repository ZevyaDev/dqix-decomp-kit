import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
GAME_STATE = 0x020F33D8
WALKING_EFFECTS = 0x02108F0C
BATTLE = 0x02114E04
GARREK = 3
POISON_FLAG = 0x2
ROUTE = ["Right", "Down", "Right", "Up", "Right", "Down"]


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def status(con, index):
    return u32(con, u32(con, GAME_STATE + 8 + 4 * index) + 0x130)


def hit_points(con):
    return [struct.unpack("<H", bytes(con.read(status(con, i) + 4, 2)))[0] for i in range(4)]


def line(con):
    walking = bytes(con.read(WALKING_EFFECTS + 0x4, 0x20))
    speed = struct.unpack("<h", bytes(con.read(u32(con, GAME_STATE + 8) + 0xB2, 2)))[0]
    return (f"f{con.frames} hp {hit_points(con)} flags {[hex(u32(con, status(con, i))) for i in range(4)]} "
            f"poison record {walking.hex()} leader speed {speed:#x}")


def save_png(con, path):
    from PIL import Image
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(path)


def play(F):
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b624", "C", "poisonwalk"))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8") as log:
        def note(tag):
            log.write(f"{line(con)} {tag}\n")
            log.flush()

        def shot(tag):
            save_png(con, os.path.join(out, f"f{con.frames:05d}_{tag}.png"))

        note("start")
        F.hold(0, ["Right"], 40)
        note("walked without poison")
        shot("before")
        garrek = status(con, GARREK)
        con.write(garrek, struct.pack("<I", u32(con, garrek) | POISON_FLAG))
        note("wrote Garrek's poison flag")
        F.run(40)
        note("stood still")
        shot("still")
        last = hit_points(con)
        drops = 0
        for key in ROUTE:
            for _ in range(60):
                F.hold(0, [key], 2)
                if con.read(BATTLE, 1)[0]:
                    note("battle started")
                    shot("battle")
                    return
                now = hit_points(con)
                if now != last:
                    drops += 1
                    note(f"points changed from {last} while holding {key}")
                    shot(f"drop{drops}")
                    for n in range(3):
                        F.hold(0, [key], 4)
                        shot(f"drop{drops}_{n}")
                    last = hit_points(con)
            note(f"held {key}")
            if drops >= 2:
                break
        F.run(30)
        note("end")
        shot("end")
