import os
import struct

import kitpaths

WIN = 0x021152F4
SIZE = 0x1E30
KEEP = [(0x40, 0x4C), (0x6C, 0x9C), (0x94C, 0x960), (0x990, 0x9B8), (0x1838, 0x1E30)]
OUT = {}
_last = {}


def out(name):
    if name not in OUT:
        OUT[name] = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b500", name))
    return OUT[name]


def write(name, line):
    d = out(name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "run.log"), "a") as fh:
        fh.write(line + "\n")


def u32(F, addr):
    return struct.unpack("<I", bytes(F.cons[0].read(addr, 4)))[0]


def watch(F, name, frames):
    for _ in range(frames):
        F.run(1)
        _log(F, name)


def shot(F, name, tag):
    from PIL import Image
    d = out(name)
    os.makedirs(d, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(d, f"{tag}.png"))
    write(name, f"f{con.frames} shot {tag}")


def press(F, name, key, wait, tag=None):
    F.cons[0].set_keys([key])
    watch(F, name, 3)
    F.cons[0].set_keys([])
    watch(F, name, wait)
    if tag:
        shot(F, name, tag)


def wrap(F, name):
    orig = F.run

    def run(frames):
        r = None
        for _ in range(frames):
            r = orig(1)
            _log(F, name)
        return r

    F.run = run


def _log(F, name):
    con = F.cons[0]
    cur = bytes(con.read(WIN, SIZE))
    prev = _last.get(name)
    if prev is None:
        prev = bytes(SIZE)
    for lo, hi in KEEP:
        if cur[lo:hi] != prev[lo:hi]:
            for off in range(lo, hi):
                if cur[off] != prev[off]:
                    write(name, f"f{con.frames} +{off:#x} {prev[off]:#04x}->{cur[off]:#04x}")
    if prev[0x6C:0x70] != cur[0x6C:0x70] or prev[0x4C:0x50] != cur[0x4C:0x50]:
        ptr = struct.unpack("<I", cur[0x4C:0x50])[0]
        n = struct.unpack("<I", cur[0x6C:0x70])[0]
        if 0x02000000 <= ptr < 0x02400000 and n < 0x400:
            txt = bytes(con.read(ptr, n * 2))
            write(name, f"f{con.frames} text n={n} " + " ".join(f"{struct.unpack('<H', txt[i:i+2])[0]:04x}" for i in range(0, len(txt) - 1, 2)))
    _last[name] = cur
