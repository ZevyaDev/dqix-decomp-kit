import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b13", "M1", "canvassmap")
TAKE_MAP = os.environ.get("B13M1_TAKE_MAP", "1") == "1"


def run_dir():
    path = OUT
    n = 2
    while os.path.exists(path):
        path = f"{OUT}.r{n}"
        n += 1
    os.makedirs(path)
    return path


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    out = run_dir()
    log = open(os.path.join(out, "canvassmap.log"), "w", encoding="utf-8")
    log.write(f"take_map {TAKE_MAP}\n")

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        log.write(f"f{con.frames} shot {name}\n")
        log.flush()

    def press(key, wait, name):
        F.hold(0, [key], 3)
        F.run(wait)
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
    if TAKE_MAP:
        press("A", 300, "map_yes")
        for n in range(6):
            press("A", 120, f"list_a{n}")
    else:
        press("Down", 30, "map_no")
    for n in range(8):
        press("A", 150, f"a{n}")
    F.run(600)
    shot("waiting")
    log.close()
