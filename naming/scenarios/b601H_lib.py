import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def u8(con, addr):
    return con.read(addr, 1)[0]


def in_ram(addr):
    return 0x02000000 <= addr < 0x02400000


def save_png(con, path):
    from PIL import Image
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(path)


def watch(F, play, name, points, frame=None):
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "H", name))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, f"{name}.log"), "w", encoding="utf-8", newline="\n")
    probe = load("b13M5_watch").probe_of(F)
    forward = probe.hit
    handles = [con.add_breakpoint(addr) for addr in points]
    seen = {}
    base = type(F)

    def note(rows):
        for key, value, picture in rows:
            if seen.get(key) == value:
                continue
            seen[key] = value
            log.write(f"f{con.frames} {key} {value}\n")
            log.flush()
            if picture:
                save_png(con, os.path.join(out, f"f{con.frames:05d}_{picture}.png"))

    def hit(brk):
        reader = points.get(brk.pc & ~1)
        if reader:
            note(reader(con, con.regs()))
        forward(brk)

    class Watched(base):
        def run(self, frames):
            result = None
            for _ in range(frames):
                result = base.run(self, 1)
                if frame:
                    note(frame(con))
            return result

        def hold(self, i, keys, frames):
            log.write(f"f{con.frames} press {'+'.join(keys)}\n")
            result = base.hold(self, i, keys, frames)
            save_png(con, os.path.join(out, f"f{con.frames:05d}_press_{'_'.join(keys)}.png"))
            return result

    probe.hit = hit
    F.__class__ = Watched
    try:
        play(F)
    finally:
        F.__class__ = base
        probe.hit = forward
        for handle in handles:
            con.remove_point(handle)
        log.close()
