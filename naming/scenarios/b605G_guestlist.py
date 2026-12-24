import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b605", "G", "guestlist"))
ZONE = 0x020FB3F0
QUESTERS_REST = ZONE + 0x840
RECEPTION = 0x02388BAC
GUEST_LIST = RECEPTION + 0x410
WINDOW = 0x021152F4
FIELDS = [(off, "B") for off in range(0x0C)] + [
    (0x0C, "h"), (0x0E, "h"), (0x1C, "i"), (0x20, "H"), (0x3B, "B"), (0x5C, "i"), (0x16C, "i"), (0x174, "i")]


def play(F):
    import dqix_flows
    from PIL import Image

    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "guestlist.log"), "w", encoding="utf-8")
    last = {}

    def note(text):
        log.write(f"f{con.frames} {text}\n")
        log.flush()

    def value(addr, form):
        return struct.unpack("<" + form, bytes(con.read(addr, struct.calcsize(form))))[0]

    def reception():
        return value(RECEPTION + 4, "h"), value(RECEPTION + 6, "h")

    def guests():
        return value(QUESTERS_REST + 0x1B34, "i"), value(QUESTERS_REST + 0x1B38, "i")

    def record(i):
        pointer = value(GUEST_LIST + 0xF4 + 4 * i, "I")
        if not pointer:
            return "none"
        raw = bytes(con.read(pointer, 0x78))
        word = struct.unpack("<I", raw[0xC:0x10])[0]
        name = raw[:11].split(b"\0")[0].hex()
        return (f"{pointer:#x} name {name} year {raw[0xB] & 0x7F} vocation {word & 15} kind {word >> 4 & 15} "
                f"level {word >> 8 & 127} month {word >> 15 & 15} day {word >> 19 & 31} f_6 {word >> 30 & 1}")

    def sample():
        now = {"reception": reception()}
        if now["reception"][0] == 4:
            for off, form in FIELDS:
                now[f"+{off:#x}"] = value(GUEST_LIST + off, form)
        now["open"] = value(WINDOW + 0x998, "i")
        now["message"] = value(WINDOW + 0x9A0, "i")
        now["guests"] = guests()
        changed = " ".join(f"{k}={v}" for k, v in now.items() if last.get(k) != v)
        last.clear()
        last.update(now)
        if changed:
            note(changed)

    def watch(frames):
        for _ in range(frames):
            F.run(1)
            sample()

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"{con.frames:05d}_{name}.png"))
        note(f"shot {name}")

    def press(key, frames=60, name=None):
        con.set_keys([key])
        watch(4)
        con.set_keys([])
        watch(frames)
        if name:
            shot(name)

    def listing(name):
        for i in range(max(0, min(guests()[1], 30))):
            note(f"{name} {i}: {record(i)}")

    def until(test, key, tries, frames, name):
        for i in range(tries):
            if test():
                return True
            press(key, frames, f"{name}{i}")
        return test()

    def sub_state():
        return value(GUEST_LIST + 1, "B"), value(GUEST_LIST + 2, "B")

    try:
        watch(30)
        note(f"start guests {guests()}")
        F.go_npc(0, dqix_flows.NPC["Erinn"])
        watch(90)
        until(lambda: reception() == (2, 2), "A", 12, 90, "talk")
        watch(30)
        shot("menu")
        press("Down", 30)
        press("Down", 30, "menu_third")
        press("A", 240, "after_pick")
        until(lambda: reception()[0] != 4 or sub_state() == (4, 1), "A", 8, 90, "intro")
        shot("list")
        listing("list")
        press("Down", 40, "down")
        press("Right", 60, "right")
        press("Left", 60, "left")
        press("Up", 40, "up")
        for name, downs in (("cancel", 2), ("first", 0), ("first_again", 0), ("second", 1)):
            if reception()[0] != 4:
                break
            press("A", 60, f"{name}_window")
            for _ in range(downs):
                press("Down", 30)
            shot(f"{name}_cursor")
            press("A", 120, f"{name}_picked")
            until(lambda: reception()[0] != 4 or sub_state() == (4, 1), "A", 10, 90, f"{name}_page")
            shot(f"{name}_done")
            listing(name)
        press("B", 60, "leaving")
        watch(240)
        shot("back")
    finally:
        log.close()
