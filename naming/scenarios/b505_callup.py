import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b505", "callup"))
OBJ = 0x02388BAC
KEYS = [("A", 120), ("A", 180), ("Down", 30), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150),
        ("Up", 30)]
AFTER = [("A", 150), ("A", 150), ("A", 150)]


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n")

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))

    def line(tag):
        b = bytes(con.read(OBJ + 0x480, 0x44))
        u = lambda a, n=1: int.from_bytes(bytes(con.read(a, n)), "little", signed=True)
        owners = [u(0x020F384C + 0x964 * i + 0x568, 2) for i in range(4)]
        res = struct.unpack("<I", bytes(con.read(0x022A6C28 - 0x022A6C28 + 0x020F33D8, 4)))[0]
        tasks = [(bytes(con.read(res + 0x373C + 0x48 * i, 0xC))) for i in range(4)]
        party = 0x020F33D8 + 0x2A04
        count = u(party + 0x2C8C)
        patty = [(((u(party + 0xF80 + 0x23C * i) & 0x3F) ^ 0x20) - 0x20, u(party + 0xF80 + 0x23C * i + 0x13F) & 7) for i in range(count)]
        obj = struct.unpack("<I", bytes(con.read(0x020F33D8 + 8 + 4 * 3, 4)))[0]
        pos = struct.unpack("<ii", bytes(con.read(obj + 0x44, 8))) if 0x02000000 <= obj < 0x02400000 else None
        log.write(f"f{con.frames} {tag} patty {patty} pos3 {pos} screen {u(OBJ + 0x4A3)} state {u(OBJ + 0x4A4)} hubStep {u(OBJ + 0x4BC)} "
                  f"slot {u(OBJ + 0x4A2)} selected {u(OBJ + 0x480, 2)} owners {owners} "
                  f"tasks {[(t[0], t[0xA], t[0xB]) for t in tasks]}\n")

    F.run(30)
    for _ in range(3):
        if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
            break
        F.hold(0, ["Down"], 20)
        F.run(20)
    for n, (key, wait) in enumerate(KEYS):
        F.hold(0, [key], 3)
        F.run(wait)
        shot(f"p{n:02d}{key}")
        line(f"p{n:02d}{key}")
    F.hold(0, ["A"], 3)
    F.run(150)
    line("selected")
    F.hold(0, ["A"], 3)
    for n in range(300):
        F.run(1)
        line("callup")
        if n % 50 == 0:
            shot(f"c{n:03d}")
    for n, (key, wait) in enumerate(AFTER):
        F.hold(0, [key], 3)
        F.run(wait)
        shot(f"a{n:02d}{key}")
        line(f"a{n:02d}{key}")
    log.close()
