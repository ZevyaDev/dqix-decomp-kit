import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
RECEPTION = 0x02388BAC
RESOURCES = 0x022A6C28
TAG_MODE = RECEPTION + 0x7E0
BOSS = 1
FIELDS = {"state": ("<h", 0x4), "step": ("<h", 0x6), "+0x13e8": ("B", 0x13E8), "+0x13e9": ("B", 0x13E9), "+0x13eb": ("B", 0x13EB),
          "+0x13ed": ("B", 0x13ED), "+0x13ee": ("B", 0x13EE), "+0x13ef": ("B", 0x13EF), "+0x13f0": ("<i", 0x13F0),
          "+0x13f4": ("<i", 0x13F4), "tag state": ("B", 0x7E0), "tag +0x733": ("B", 0xF13)}


def play(F):
    import dqix_flows
    from PIL import Image
    con, plain, last = F.cons[0], F.run, {}
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b619", "L", "bossgift"))
    os.makedirs(out)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n")

    def write(line):
        log.write(f"f{con.frames} {line}\n")
        log.flush()

    def check():
        raw = bytes(con.read(RECEPTION, 0x1414))
        now = {name: struct.unpack_from(fmt, raw, off)[0] for name, (fmt, off) in FIELDS.items()}
        lines = [f"{k} {last.get(k)} -> {v}" for k, v in now.items() if v != last.get(k)]
        last.update(now)
        if lines:
            write(" | ".join(lines))

    def run(frames):
        result = None
        while frames > 0:
            result = plain(min(frames, 5))
            frames -= 5
            check()
        return result

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        write(f"shot {name}")

    def press(key, frames, name):
        F.hold(0, [key], 3)
        F.run(frames)
        shot(name)

    F.run = run
    try:
        F.run(30)
        F.go_npc(0, dqix_flows.NPC["Erinn"])
        F.run(90)
        dqix_flows.advance(F, 0, 1)
        dqix_flows.menu_pick(F, 0, 1)
        press("Down", 20, "pick")
        press("A", 240, "pointers_question")
        press("Down", 30, "pointers_no")
        press("A", 240, "map_question")
        press("A", 300, "map_yes")
        press("A", 150, "map_pick")
        for n in range(4):
            press("A", 150, f"list_a{n}")
        for n in range(4):
            press("A", 150, f"a{n}")
        F.run(600)
        shot("waiting")
        task, = struct.unpack("<I", bytes(con.read(RESOURCES + 0x3B48, 4)))
        con.write(task + 0x28, bytes([BOSS, 1]))
        con.write(TAG_MODE + 0x733, bytes([1]))
        write(f"wrote wireless task {task:#x} +0x28 {BOSS} and +0x29 1, tag mode +0x733 1")
        for n in range(80):
            F.run(20)
            if last["step"] != 6:
                break
            if n % 10 == 9:
                press("A", 20, f"scene{n}")
        for n in range(24):
            F.run(10)
            if n % 2 == 0 or last["+0x13e8"]:
                shot(f"gift{n}_step{last['step']:x}")
        for n in range(14):
            press("A", 120, f"after{n}_step{last['step']:x}")
    finally:
        F.run = plain
        log.close()
