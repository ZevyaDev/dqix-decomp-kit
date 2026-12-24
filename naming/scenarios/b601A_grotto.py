import importlib.util
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = load("b545_icepit")
START = BASE.START
ZONE = 0x020FB3F0
POPUP_TASK = 0x022A5CA4
ENTRY = 0x020F33D8 + 0x3F8
WINDOW = 0x021152F4
READS = [("zone +0x0", ZONE, 2), ("zone +0x23b8", ZONE + 0x23B8, 1), ("popup task +0x0", POPUP_TASK, 1),
         ("popup task +0x1", POPUP_TASK + 1, 1), ("popup task +0x2", POPUP_TASK + 2, 1),
         ("popup task +0x38", POPUP_TASK + 0x38, 4), ("entry +0x0", ENTRY, 2), ("entry +0x7", ENTRY + 7, 1),
         ("entry +0xc", ENTRY + 0xC, 1), ("window +0x998", WINDOW + 0x998, 1), ("window +0x9a0", WINDOW + 0x9A0, 4),
         ("window +0x19af", WINDOW + 0x19AF, 1)]
SHOTS = ("zone +0x23b8", "popup task +0x1", "popup task +0x38")


def play(F):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "A", "grotto"))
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
                result = plain(1)
                frames -= 1
                for tag, address, size in READS:
                    now = int.from_bytes(bytes(con.read(address, size)), "little")
                    if now != last.get(tag):
                        log.write(f"f{con.frames} {tag} {last.get(tag)} -> {now:#x}\n")
                        log.flush()
                        last[tag] = now
                        if tag in SHOTS:
                            shot(tag.replace(" ", "_") + f"_{now:x}")
            return result

        F.run = run
        try:
            BASE.play(F)
            F.run(200)
        finally:
            F.run = plain
