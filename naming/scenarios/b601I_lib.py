import importlib.util
import os
import struct

import kitpaths

GAME_STATE = 0x020F33D8
SEGMENT = 0x02107850


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def in_ram(addr):
    return 0x02000000 <= addr < 0x02400000


def game_object(con, index):
    addr = u32(con, GAME_STATE + 8 + 4 * index)
    return addr if in_ram(addr) else 0


def animation_name(con, obj):
    record = u32(con, obj + 0x14)
    if not in_ram(record):
        return ""
    return bytes(con.read(record, 16)).split(b"\0")[0].decode("latin-1")


def folder(name):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "I", name))
    os.makedirs(out, exist_ok=True)
    return out


def save_png(con, path):
    from PIL import Image
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(path)


def watch(F, play, sample, name):
    base = type(F)
    out = folder(name)
    log = open(os.path.join(out, f"{name}.log"), "w", encoding="utf-8")
    seen = {}

    def note(con):
        for key, value, text, png in sample(con):
            if seen.get(key) == value:
                continue
            seen[key] = value
            log.write(f"f{con.frames} {key} {text}\n")
            if png:
                save_png(con, os.path.join(out, f"f{con.frames:05d}_{png}.png"))
        log.flush()

    class Watched(base):
        def run(self, frames):
            result = None
            for _ in range(frames):
                result = base.run(self, 1)
                note(self.cons[0])
            return result

        def hold(self, i, keys, frames):
            log.write(f"f{self.cons[0].frames} press {'+'.join(keys)}\n")
            return base.hold(self, i, keys, frames)

    F.__class__ = Watched
    try:
        play(F)
    finally:
        F.__class__ = base
        log.close()
