import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names/b512/quests"))
QUEST_MENU = 0x0217101C
FLAG_MANAGER = 0x02108844
QUEST_MANAGER = 0x02109418
MESSAGE_WINDOW = 0x0210781C


def press(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "run.log"), "w")
    seen = set()

    def u32(a):
        return struct.unpack("<I", con.read(a, 4))[0]

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"{name}.png"))

    def snap(tag):
        d = u32(QUEST_MENU) - 0x2904
        for _ in range(8):
            b = bytes(con.read(d, 0xe4))
            if b[0xd6] == 0:
                break
            F.run(15)
        q = struct.unpack_from("<h", b, 0xd2)[0]
        qid = con.read(QUEST_MANAGER + 0xAC + q, 1)[0] if 0 <= q < 0xcc else None
        nib = None
        done = None
        if qid is not None and qid < 0xcc:
            nib = con.read(FLAG_MANAGER + 0x2CC + qid // 2, 1)[0] >> (4 * (qid % 2)) & 0xF
            bits = con.read(QUEST_MANAGER + 0x84 + qid // 8, 1)[0]
            done = (bits >> (qid % 8)) & 1
        da = struct.unpack_from("<H", b, 0xda)[0]
        extra = ""
        if qid is not None and qid < 0xcc:
            stamp = bytes(con.read(QUEST_MANAGER + 0x178 + 4 * qid, 4)).hex()
            held = (con.read(QUEST_MANAGER + 0x4a8 + qid // 8, 1)[0] >> (qid % 8)) & 1
            count = con.read(QUEST_MANAGER, 1)[0]
            record = None
            for n in range(min(count, 8)):
                rec = bytes(con.read(QUEST_MANAGER + 4 + 16 * n, 16))
                if struct.unpack_from("<I", rec, 0)[0] & 0x1FF == qid:
                    record = rec.hex()
            window = u32(MESSAGE_WINDOW)
            p60 = u32(window + 0x60)
            text = bytes(con.read(p60, 0x60)).split(b"\0")[0].decode("latin-1") if 0x02000000 <= p60 < 0x02400000 else None
            numbers = struct.unpack("<5i", con.read(window + 0x8b0, 20))
            extra = f" stamp {stamp} held {held} record {record} numbers {numbers} p5c {u32(window + 0x5c):#x} p60 {p60:#x} p64 {u32(window + 0x64):#x} text {text!r}"
        log.write(f"f{con.frames} {tag} disp {d:#x} num {q} id {qid} nibble {nib} completed {done} d4 {b[0xd4]} d5 {b[0xd5]} d6 {b[0xd6]} da {da:#x} dc {b[0xdc]} dd {b[0xdd]} df {b[0xdf]}{extra}\n")
        log.flush()
        key = (nib, done, da, b[0xdd])
        if key not in seen:
            seen.add(key)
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
    for page in range(11):
        for i in range(8):
            snap(f"normal_p{page}_e{i}")
            press(F, "Down", 40)
        press(F, "Right", 60)
    press(F, "B", 60)
    press(F, "Down", 30)
    press(F, "A", 150)
    for page in range(8):
        for i in range(8):
            snap(f"extra_p{page}_e{i}")
            press(F, "Down", 40)
        press(F, "Right", 60)
    for _ in range(5):
        press(F, "B", 60)
    log.close()
