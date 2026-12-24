import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
RESOURCES = 0x022A6C28


def play(F):
    import dqix_flows
    from PIL import Image

    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "C", "canvass"))
    os.makedirs(out, exist_ok=True)
    con = F.cons[0]
    fh = open(os.path.join(out, "canvass.log"), "w", encoding="utf-8")
    last = [None]

    def u8(addr):
        return con.read(addr, 1)[0]

    def u32(addr):
        return struct.unpack("<I", bytes(con.read(addr, 4)))[0]

    def state():
        task = u32(RESOURCES + 0x3B48)
        session = u32(task + 0x24)
        line = (f"task +0 {u8(task):#x} +1 {u8(task + 1)} +8 {u32(task + 8):#x} +20 {u8(task + 0x20)} "
                f"+21 {u8(task + 0x21):#x} +24 {session:#x} +28 {u8(task + 0x28)} +32 {u8(task + 0x32)} "
                f"+34 {u32(task + 0x34):#x} +38 {u32(task + 0x38):#x}")
        if 0x02000000 <= session < 0x02400000:
            line += (f" session +28 {u32(session + 0x28):#x} +2c {u8(session + 0x2C)} +30 {u32(session + 0x30)} "
                     f"+374 {u8(session + 0x374):#x} +37c {u32(session + 0x37C):#x} +380 {u32(session + 0x380):#x}")
        return line

    def watch(frames):
        for _ in range(frames):
            F.run(1)
            now = state()
            if now != last[0]:
                fh.write(f"f{con.frames} {now}\n")
                fh.flush()
                last[0] = now

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        fh.write(f"f{con.frames} shot {name}\n")

    def press(key, wait, name):
        F.hold(0, [key], 3)
        watch(wait)
        shot(name)

    F.run(30)
    F.go_npc(0, dqix_flows.NPC["Erinn"])
    F.run(90)
    dqix_flows.advance(F, 0, 1)
    dqix_flows.menu_pick(F, 0, 1)
    press("Down", 20, "pick")
    press("A", 240, "pointers_question")
    press("Down", 30, "pointers_no")
    press("A", 240, "map_question")
    press("Down", 30, "map_no")
    for n in range(6):
        press("A", 150, f"a{n}")
    watch(300)
    shot("waiting")
    press("B", 120, "finish_question")
    press("A", 300, "finish_yes")
    for n in range(3):
        press("A", 150, f"exit_a{n}")
    fh.close()
