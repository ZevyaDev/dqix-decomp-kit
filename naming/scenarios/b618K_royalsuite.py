import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b618", "K", "royalsuite"))
ZONE = 0x020FB3F0
QUESTERS_REST = ZONE + 0x840
RECEPTION = 0x02388BAC
GUEST_LIST = RECEPTION + 0x410
RECORD_SIZE = 0xE8
RECORD_COUNT = 30


def play(F):
    import dqix_flows
    from PIL import Image

    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "royalsuite.log"), "w", encoding="utf-8")
    last = {}

    def note(text):
        log.write(f"f{con.frames} {text}\n")
        log.flush()

    def value(addr, form):
        return struct.unpack("<" + form, bytes(con.read(addr, struct.calcsize(form))))[0]

    def reception():
        return value(RECEPTION + 4, "h"), value(RECEPTION + 6, "h")

    def sub_state():
        return value(GUEST_LIST + 1, "B"), value(GUEST_LIST + 2, "B")

    def cursor_row():
        return value(GUEST_LIST + 6, "B")

    def tail():
        total, occupied = struct.unpack("<ii", bytes(con.read(QUESTERS_REST + 0x1B34, 8)))
        kept = struct.unpack("<3I", bytes(con.read(QUESTERS_REST + 0x1B68, 12)))
        return f"total {total} occupied {occupied} kept {[hex(number) for number in kept]}"

    def records(name):
        raw = bytes(con.read(QUESTERS_REST, RECORD_SIZE * RECORD_COUNT))
        note(f"{name} {tail()}")
        for i in range(RECORD_COUNT):
            record = raw[RECORD_SIZE * i:RECORD_SIZE * (i + 1)]
            word, number = struct.unpack("<II", record[0xC:0x14])
            text = record[:11].split(b"\0")[0].hex()
            note(f"{name} record {i} name {text} suite {word >> 4 & 15} slot {number & 3} guest {number >> 2}")

    def sample():
        now = {"reception": reception(), "tail": tail()}
        if now["reception"][0] == 4:
            now["sub"] = sub_state()
            now["row"] = cursor_row()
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

    def until(test, key, tries, frames, name):
        for i in range(tries):
            if test():
                return True
            press(key, frames, f"{name}{i}")
        return test()

    def listed():
        return reception()[0] != 4 or sub_state() == (4, 1)

    try:
        watch(30)
        F.go_npc(0, dqix_flows.NPC["Erinn"])
        watch(90)
        until(lambda: reception() == (2, 2), "A", 12, 90, "talk")
        watch(30)
        press("Down", 30)
        press("Down", 30)
        press("A", 240)
        until(listed, "A", 8, 90, "intro")
        shot("list")
        records("start")
        for name, row in (("to_royal", 1), ("to_standard", 0)):
            if reception()[0] != 4:
                break
            until(lambda: cursor_row() == row, "Down" if row else "Up", 8, 40, f"{name}_row")
            press("A", 60, f"{name}_window")
            press("A", 120, f"{name}_picked")
            until(listed, "A", 10, 90, f"{name}_page")
            shot(f"{name}_done")
            records(name)
        press("B", 60, "leaving")
        watch(240)
        shot("back")
    finally:
        log.close()
