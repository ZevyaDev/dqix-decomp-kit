import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
RESOURCES = 0x022A6C28
SCREEN = 0x02389AC8
GIFT = SCREEN + 0x1E0
MASTER_BRIGHTNESS = (0x0400006C, 0x0400106C)
BOSS = 1
FIELDS = {"appearanceId": ("b", 0x12D), "modelTask": ("<i", 0x130), "bgTask": ("<i", 0x134), "scriptBGTask": ("<i", 0x138),
          "scriptTask": ("<i", 0x13C), "state": ("B", 0x140), "step": ("b", 0x141), "timer": ("B", 0x142), "+0x143": ("B", 0x143),
          "+0x144": ("<3i", 0x144), "+0x150": ("<3i", 0x150), "+0x160": ("<i", 0x160)}


def play(F):
    import dqix_flows
    from PIL import Image
    con, plain, last = F.cons[0], F.run, {}
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "F", "bossmap"))
    os.makedirs(out)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n")
    watching = [False]

    def write(line):
        log.write(f"f{con.frames} {line}\n")
        log.flush()

    def status():
        raw = bytes(con.read(GIFT, 0x164))
        now = {}
        for name, (fmt, off) in FIELDS.items():
            value = struct.unpack_from(fmt, raw, off)
            now[name] = value[0] if len(value) == 1 else tuple(f"{v & 0xFFFFFFFF:#x}" for v in value)
        screen = bytes(con.read(SCREEN + 0xEC, 3))
        now["screen state"], now["screen step"] = screen[0], screen[2]
        now["screen +0x344"] = con.read(SCREEN + 0x344, 1)[0]
        return now

    def run(frames):
        result = None
        while frames > 0:
            result = plain(min(frames, 1 if watching[0] else 10))
            frames -= 1 if watching[0] else 10
            if watching[0]:
                now = status()
                lines = [f"{k} {last.get(k)} -> {v}" for k, v in now.items() if v != last.get(k)]
                last.update(now)
                if [line for line in lines if not line.startswith("timer")] and lines:
                    write(" | ".join(lines))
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
        watching[0] = True
        F.run(2)
        task, = struct.unpack("<I", bytes(con.read(RESOURCES + 0x3B48, 4)))
        write(f"wireless task {task:#x} +0x28 {bytes(con.read(task + 0x28, 2)).hex()}")
        con.write(task + 0x28, bytes([BOSS, 1]))
        write(f"wrote wireless task +0x28 {BOSS} and +0x29 1")
        for n in range(150):
            F.run(8)
            now = status()
            shot(f"scene_{now['state']}_{now['step']}")
            if now["state"] == 3:
                break
        F.run(60)
        shot("revealed")
        press("A", 60, "after_a")
        for n in range(20):
            F.run(10)
            if status()["+0x143"]:
                break
        shot("scene_over")
        F.run(120)
        shot("after_scene")
        for n in range(8):
            press("A", 120, f"gift_a{n}")
    finally:
        F.run = plain
        log.close()
