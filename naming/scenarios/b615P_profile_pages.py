import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b615", "P", "pages"))
MENU = 0x02388BAC
MANAGER = MENU + 0xAC
PROFILE = 0x020F33D8 + 0x569C


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def text(address):
            return bytes(con.read(address, 0x40)).split(b"\0")[0].decode("latin1")

        def word(address):
            return struct.unpack("<I", bytes(con.read(address, 4)))[0]

        def record(name):
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))
            step, window = con.read(MENU + 0x1370, 2)
            cursor = struct.unpack("<6i", bytes(con.read(MANAGER + 0x54, 24)))
            log.write(f"f{con.frames} {name} step {step} window {window} "
                      f"items {cursor[0]} pages {cursor[1]} page {cursor[5]} "
                      f"cursorChange {word(MENU + 0x1398)} listIndices {struct.unpack('<6i', bytes(con.read(MENU + 0x13D8, 24)))} "
                      f"profile {word(PROFILE):#010x} {word(PROFILE + 4):#010x} "
                      f"title {text(MENU + 0x1400)!r} location {text(MENU + 0x1440)!r}\n")
            log.flush()

        def tap(key, wait, name):
            F.hold(0, [key], 3)
            F.run(wait)
            record(name)

        def corner(window_id):
            windows = word(MANAGER + 0x9C)
            for index in range(con.read(MANAGER + 0xB3, 1)[0]):
                window = windows + index * 0xE0
                if con.read(window + 0xC4, 1)[0] == window_id:
                    return struct.unpack("<4h", bytes(con.read(window + 0xA8, 8)))
            return None

        def touch(x, y, name):
            con.touch(x, y)
            for _ in range(4):
                F.run(1)
                log.write(f"f{con.frames} {name} held cursorChange {word(MENU + 0x1398)} "
                          f"page {struct.unpack('<i', bytes(con.read(MANAGER + 0x54 + 0x14, 4)))[0]}\n")
            con.touch()
            F.run(40)
            record(name)

        F.run(30)
        tap("X", 40, "menu")
        tap("Right", 15, "right")
        tap("Down", 15, "down0")
        tap("Down", 15, "down1")
        tap("A", 90, "misc")
        for n in range(4):
            tap("Down", 20, f"misc_down{n}")
        tap("A", 150, "profile")
        tap("A", 90, "category")
        tap("A", 90, "countries")
        width, height, tile_x, tile_y = corner(3)
        log.write(f"window 3 width {width} height {height} tileX {tile_x} tileY {tile_y}\n")
        row = (tile_y + height) * 8 - 8
        touch((tile_x + width) * 8 - 8, row, "right_arrow")
        touch(tile_x * 8 + 8, row, "left_arrow")
        touch(tile_x * 8 + 8, row, "left_arrow_again")
        touch((tile_x + width) * 4, row, "between_arrows")
        tap("B", 60, "category_back")
        for n in range(3):
            tap("Down", 30, f"category_down{n}")
        tap("A", 90, "location_unknown")
        tap("Down", 30, "row_birthday")
        tap("Down", 30, "row_title")
        tap("A", 90, "title")
        tap("Up", 30, "title_up")
        tap("A", 90, "occupations")
        tap("A", 90, "current_vocation")
        for n in range(4):
            tap("B", 60, f"exit{n}")
