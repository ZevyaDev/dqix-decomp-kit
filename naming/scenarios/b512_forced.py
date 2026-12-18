import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names/b512/forced"))
QUEST_MENU = 0x0217101C
FLAG_MANAGER = 0x02108844
QUEST_MANAGER = 0x02109418


def press(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "run.log"), "w")

    def u32(a):
        return struct.unpack("<I", con.read(a, 4))[0]

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"{name}.png"))

    d = [0]

    def snap(tag):
        for _ in range(8):
            b = bytes(con.read(d[0], 0xe4))
            if b[0xd6] == 0:
                break
            F.run(15)
        q = struct.unpack_from("<h", b, 0xd2)[0]
        qid = con.read(QUEST_MANAGER + 0xAC + q, 1)[0] if 0 <= q < 0xcc else None
        nib = con.read(FLAG_MANAGER + 0x2CC + qid // 2, 1)[0] >> (4 * (qid % 2)) & 0xF
        done = (con.read(QUEST_MANAGER + 0x84 + qid // 8, 1)[0] >> (qid % 8)) & 1
        log.write(f"f{con.frames} {tag} num {q} id {qid} nibble {nib} completed {done} d6 {b[0xd6]} da {struct.unpack_from('<H', b, 0xda)[0]:#x} dc {b[0xdc]} dd {b[0xdd]} df {b[0xdf]}\n")
        log.flush()
        shot(f"f{con.frames}_{tag}")

    F.run(30)
    press(F, "X", 60)
    press(F, "Right", 20)
    press(F, "Down", 20)
    press(F, "A", 200)
    for _ in range(5):
        press(F, "Down", 30)
    press(F, "A", 200)
    press(F, "A", 150)
    d[0] = u32(QUEST_MENU) - 0x2904
    log.write(f"f{con.frames} poke dc 0 -> 1 at {d[0] + 0xdc:#x}\n")
    con.write(d[0] + 0xdc, bytes([1]))
    for i in range(4):
        press(F, "Down", 90)
        snap(f"dc1_e{i}")
    log.write(f"f{con.frames} poke dc 1 -> 0 and df 1 -> 0 at {d[0] + 0xdc:#x}, {d[0] + 0xdf:#x}\n")
    con.write(d[0] + 0xdc, bytes([0]))
    con.write(d[0] + 0xdf, bytes([0]))
    for i in range(8):
        press(F, "Down", 90)
        snap(f"df0_e{i}")
    for _ in range(5):
        press(F, "B", 60)
    log.close()
