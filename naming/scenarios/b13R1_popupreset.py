import importlib.util
import os
import struct
import kitpaths

_spec = importlib.util.spec_from_file_location("battle", os.path.join(os.path.dirname(__file__), "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
POPUPS = 0x02104B6C
HEAD = POPUPS + 0x6D0
TAIL = POPUPS + 0x6D4
ENTRIES = POPUPS + 0x550
ZONE = 0x020FB3F0
SEARCH = [(["Right"], 120), (["Up"], 360), (["Left"], 180), (["Up"], 180), (["Left"], 120),
          (["Up"], 120), (["Right"], 240), (["Down"], 240), (["Left"], 240)]
OUT = os.path.join(kitpaths.SP, "names", "b13", "R1", "popupreset")


def u32(F, addr):
    return struct.unpack("<I", bytes(F.cons[0].read(addr, 4)))[0]


def zone(F):
    return struct.unpack("<H", bytes(F.cons[0].read(ZONE, 2)))[0]


def entry(F, i):
    raw = bytes(F.cons[0].read(ENTRIES + i * 0x18, 0x18))
    value, = struct.unpack_from("<H", raw, 0)
    return f"{value}/{raw[6]}/{raw[7]}"


def run_stem():
    os.makedirs(OUT, exist_ok=True)
    stem, n = "popupreset", 2
    while os.path.exists(os.path.join(OUT, f"{stem}.log")):
        stem, n = f"popupreset.r{n}", n + 1
    return stem


def play(F):
    from PIL import Image
    stem = run_stem()
    out = open(os.path.join(OUT, f"{stem}.log"), "w", encoding="utf-8", newline="\n")
    con = F.cons[0]
    inner = F.run
    last = [None]

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"{stem}_f{con.frames:05d}_{tag}.png"))

    def note():
        now = (u32(F, HEAD), u32(F, TAIL), zone(F), B.byte(F, B.BATTLE), entry(F, 0), entry(F, 1))
        if now != last[0]:
            x, z = F.pos(0)
            out.write(f"f{con.frames} head {now[0]} tail {now[1]} zone {now[2]} battle {now[3]} "
                      f"entry0 {now[4]} entry1 {now[5]} camera ({x:.2f}, {z:.2f})\n")
            out.flush()
            last[0] = now

    def run(frames):
        result = inner(frames)
        note()
        return result

    F.run = run
    try:
        note()
        B.play(F)
        shot("after_first")
        for keys, frames in SEARCH:
            for _ in range(frames // 6):
                if B.byte(F, B.BATTLE):
                    break
                F.hold(0, keys, 6)
            if B.byte(F, B.BATTLE):
                break
        shot("search_end")
        for _ in range(300):
            F.run(1)
        shot("second")
    finally:
        out.close()
