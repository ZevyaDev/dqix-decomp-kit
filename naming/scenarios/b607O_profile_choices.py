import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b607", "O", "choices"))
MENU = 0x02388BAC
PROFILE = 0x020F33D8 + 0x569C
KEYS = {"space": (140, 144), "a": (56, 104), "s": (73, 104), "OK": (220, 144)}


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def text(address):
            return bytes(con.read(address, 0x40)).split(b"\0")[0].decode("latin1")

        def record(name):
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))
            step, window = con.read(MENU + 0x1370, 2)
            indices = struct.unpack("<6i", bytes(con.read(MENU + 0x13D8, 24)))
            counts, = struct.unpack("<H", bytes(con.read(MENU + 0x13C4, 2)))
            word, = struct.unpack("<I", bytes(con.read(PROFILE + 4, 4)))
            location = word >> 9 & 0x3FF
            checker = bytes(con.read(MENU + 0x1480 + 0x18, 0x24)).hex()
            log.write(f"f{con.frames} {name} step {step} window {window} indices {indices} "
                      f"dqLocations {counts & 31} location {location} text {text(MENU + 0x1440)!r} "
                      f"title {text(MENU + 0x1400)!r} checker {checker}\n")
            log.flush()

        def tap(key, wait, name):
            F.hold(0, [key], 3)
            F.run(wait)
            record(name)

        def touch(key, wait, name):
            con.touch(*KEYS[key])
            F.run(4)
            con.touch()
            F.run(wait)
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

        tap("A", 90, "category0")
        tap("A", 90, "countries")
        tap("Down", 30, "country_down")
        tap("A", 90, "country_chosen")

        tap("A", 90, "category1")
        tap("Down", 30, "category1_down")
        tap("A", 90, "continents")
        tap("Down", 30, "continent_down")
        tap("A", 90, "continent_chosen")

        tap("A", 90, "category2")
        tap("Down", 30, "category2_down")
        tap("A", 90, "dq_locations")
        tap("Down", 30, "dq_location_down")
        tap("A", 90, "dq_location_chosen")

        tap("Down", 30, "row_birthday")
        tap("Down", 30, "row_title")
        tap("A", 90, "title")
        tap("Up", 30, "title_up")
        tap("A", 90, "occupations")
        tap("Right", 40, "occupations_page")
        tap("B", 60, "title_back")
        tap("B", 60, "profile_back")

        tap("Down", 30, "row_speech")
        tap("Down", 30, "row_greeting")
        tap("A", 150, "greeting")
        touch("OK", 150, "greeting_unchanged")
        tap("A", 150, "greeting_again")
        for n, key in enumerate(["space", "a", "s", "s"]):
            touch(key, 20, f"typed{n}_{key}")
        touch("OK", 150, "greeting_checked")
        tap("A", 60, "message_closed")
