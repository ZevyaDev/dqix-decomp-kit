import importlib.util
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L = load("b600F_lib")
NAME = os.environ.get("B600F_BASE", "b458_profile")
BASE = load(NAME)
START = BASE.START
MENU = 0x02388BAC
READS = [("window +0x998", lambda con: 0x021152F4 + 0x998, 4), ("window +0x9a0", lambda con: 0x021152F4 + 0x9A0, 4),
         ("GameState +0x63d4", lambda con: 0x020F33D8 + 0x63D4, 1), ("menu +0x384", lambda con: MENU + 0x384, 1),
         ("menu +0x4a3", lambda con: MENU + 0x4A3, 2), ("menu +0x1370", lambda con: MENU + 0x1370, 2)]


def play(F):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "F", "state_" + NAME))
    os.makedirs(out, exist_ok=True)
    con, plain, last = F.cons[0], F.run, {}

    def shot(tag):
        from PIL import Image
        Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{tag}.png"))

    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def run(frames):
            result = None
            while frames > 0:
                result = plain(min(frames, 2))
                frames -= 2
                for tag, where, size in READS:
                    now = int.from_bytes(bytes(con.read(where(con), size)), "little")
                    if now != last.get(tag):
                        log.write(f"f{con.frames} {tag} {last.get(tag)} -> {now:#x}\n")
                        log.flush()
                        last[tag] = now
                        if tag == "GameState +0x63d4" or tag == "window +0x998":
                            shot(tag.split("+0x")[1] + f"_{now:x}")
            return result

        F.run = run
        try:
            BASE.play(F)
        finally:
            F.run = plain
