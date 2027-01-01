import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b12M5_recruit_done", os.path.join(os.path.dirname(__file__), "b12M5_recruit_done.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

START = M.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b622", "B", "longname"))
KEYS = [("Down", 30, "")] * 4 + [("Right", 30, "")] * 2 + [("Right", 30, "question_key"), ("A", 60, "random_name")]
KEYS += [("Up", 30, ""), ("Left", 30, ""), ("Left", 30, "letter_key")]
KEYS += [("A", 40, "")] * 7 + [("A", 40, "typed"), ("Start", 90, "checked")]


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))

    F.run(30)
    for _ in range(3):
        if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
            break
        F.hold(0, ["Down"], 20)
        F.run(20)
    else:
        raise RuntimeError("b622B_longname: Patty did not answer")
    for key, wait in M.PART + M.recruit(0):
        F.hold(0, [key], 3)
        F.run(wait)
    for key, wait, tag in KEYS:
        F.hold(0, [key], 3)
        F.run(wait)
        if tag:
            shot(tag)
