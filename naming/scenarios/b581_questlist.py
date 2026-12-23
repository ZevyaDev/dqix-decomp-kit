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
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b581", "questlist"))


def press(F, name, key, wait):
    from PIL import Image
    Q.press(F, key, wait)
    os.makedirs(OUT, exist_ok=True)
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{F.cons[0].frames}_{name}.png"))


def play(F):
    F.run(30)
    press(F, "menu", "X", 60)
    press(F, "right", "Right", 20)
    press(F, "down", "Down", 20)
    press(F, "records", "A", 200)
    for _ in range(5):
        press(F, "down", "Down", 30)
    press(F, "quests", "A", 200)
    press(F, "normal", "A", 150)
    press(F, "select", "Select", 90)
    press(F, "select_again", "Select", 90)
    press(F, "back", "B", 90)
    press(F, "cursor_down", "Down", 60)
    press(F, "second_list", "A", 150)
    for _ in range(4):
        press(F, "close", "B", 60)
