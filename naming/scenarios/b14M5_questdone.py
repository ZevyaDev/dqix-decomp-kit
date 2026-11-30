import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


Q = load("quests")
START = Q.START
QUEST_MANAGER = 0x02109418
NUMBERS = (1, 2, 3, 4, 5, 90, 92, 108)
LOG = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M5", "questdone"))


def note(F, out):
    con = F.cons[0]
    ids = con.read(QUEST_MANAGER + 0xAC, 0xCC)
    bits = con.read(QUEST_MANAGER + 0x84, 0x1A)
    for number in NUMBERS:
        quest = ids[number]
        out.append(f"  number {number:03d} id {quest:#x} bit+0x84 {(bits[quest >> 3] >> (quest & 7)) & 1}")


def snap(F, name, out):
    from PIL import Image
    con = F.cons[0]
    path = f"{LOG}_f{con.frames}_{name}.png"
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(path)
    out.append(f"f{con.frames} {name} {os.path.basename(path)}")


def play(F):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    out = []
    F.run(30)
    Q.press(F, "X", 60)
    Q.press(F, "Right", 20)
    Q.press(F, "Down", 20)
    Q.press(F, "A", 200)
    for _ in range(5):
        Q.press(F, "Down", 30)
    Q.press(F, "A", 200)
    Q.press(F, "A", 150)
    note(F, out)
    snap(F, "q090", out)
    for name in ("q092", "q108", "q001", "q002"):
        Q.press(F, "Down", 90)
        snap(F, name, out)
    for _ in range(4):
        Q.press(F, "B", 60)
    with open(LOG + ".log", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
