import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b605", "guestlist"))


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)

    def press(key, frames, name):
        F.hold(0, [key], 3)
        F.run(frames)
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))
        print(con.frames, name, key)

    F.run(30)
    F.go_npc(0, dqix_flows.NPC["Erinn"])
    F.run(90)
    dqix_flows.advance(F, 0, 1)
    dqix_flows.menu_pick(F, 0, 2)
    F.run(60)
    for n in range(3):
        press("A", 150, f"a{n}")
    press("Right", 60, "right")
    press("Down", 40, "down")
    press("A", 150, "open")
    press("A", 150, "open2")
    for n in range(5):
        press("B", 150, f"b{n}")
