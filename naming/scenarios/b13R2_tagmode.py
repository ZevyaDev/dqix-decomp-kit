import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b13", "R2", "tagmode")
DRIVER_READY = 0x021142E0


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    run = 1
    while os.path.exists(os.path.join(OUT, f"tagmode.{run}.log")):
        run += 1
    log = open(os.path.join(OUT, f"tagmode.{run}.log"), "w", encoding="utf-8", newline="\n")
    last = [None]

    def check():
        value = struct.unpack("<H", bytes(con.read(DRIVER_READY, 2)))[0]
        if value != last[0]:
            log.write(f"f{con.frames} u16 {DRIVER_READY:#x} = {value}\n")
            log.flush()
            last[0] = value

    def wait(frames):
        for _ in range(frames):
            F.run(1)
            check()

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"tagmode.{run}.f{con.frames}_{name}.png"))
        log.write(f"f{con.frames} shot {name}\n")
        log.flush()

    def press(key, frames, name):
        F.hold(0, [key], 3)
        check()
        wait(frames)
        shot(name)

    check()
    wait(30)
    F.go_npc(0, dqix_flows.NPC["Erinn"])
    check()
    wait(90)
    press("A", 90, "talk")
    press("Down", 15, "cursor")
    press("A", 90, "canvass")
    press("Down", 20, "pick")
    press("A", 240, "pointers_question")
    press("Down", 30, "pointers_no")
    press("A", 240, "map_question")
    press("Down", 30, "map_no")
    for n in range(6):
        press("A", 150, f"a{n}")
    wait(600)
    shot("waiting")
    press("B", 120, "finish_question")
    press("A", 300, "finish_yes")
    for n in range(6):
        press("A", 150, f"exit_a{n}")
    wait(300)
    shot("end")
    log.close()
