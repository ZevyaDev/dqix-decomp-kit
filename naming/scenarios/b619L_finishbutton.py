import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
SCREEN = 0x02389AC8


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b619", "L", "finishbutton"))
    os.makedirs(out)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n")

    def write(line):
        log.write(f"f{con.frames} {line}\n")
        log.flush()

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        write(f"shot {name}, screen +0x0 {con.read(SCREEN, 1)[0]} state {con.read(SCREEN + 0xEC, 1)[0]} step {con.read(SCREEN + 0xEE, 1)[0]}")

    def press(key, frames, name):
        F.hold(0, [key], 3)
        F.run(frames)
        shot(name)

    def touch(x, y, name):
        write(f"touch ({x}, {y})")
        con.touch(x, y)
        F.run(12)
        shot(name + "_down")
        write("release")
        con.touch()
        F.run(12)
        shot(name + "_up")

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
        touch(0x42, 0x67, "left_of_button")
        touch(0x80, 0x5E, "above_button")
        touch(0x43, 0x67, "button_edge")
        F.run(180)
        shot("question")
        press("Down", 30, "question_no")
        press("A", 180, "answered_no")
        touch(0x80, 0x67, "button")
        F.run(180)
        shot("question2")
        press("A", 300, "finish_yes")
    finally:
        log.close()
