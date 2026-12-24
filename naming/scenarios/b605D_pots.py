import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b605", "D", "pots"))
GAME_STATE = 0x020F33D8
RESOURCES = 0x022A6C28
ZONE = 0x020FB3F0
CONTAINERS = 0x02108E90
FLAGS = 0x02108844 + 0x8C
RECORD_SIZE = 0x368
SIDES = (("Up", 0.0, 1.0), ("Left", 1.0, 0.0), ("Right", -1.0, 0.0), ("Down", 0.0, -1.0))
GOLD_POT = 0x124
EMPTY_POT = 0x123


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "pots.log"), "w", encoding="utf-8", newline="\n")

    def u32(addr):
        return struct.unpack("<I", con.read(addr, 4))[0]

    def write(text):
        log.write(f"f{con.frames} {text}\n")
        log.flush()

    def shot(label):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{label}.png"))

    def record(uid):
        base = u32(ZONE + 0x478)
        for i in range(con.read(ZONE + 0x476, 1)[0]):
            if struct.unpack("<H", con.read(base + i * RECORD_SIZE, 2))[0] == uid:
                return base + i * RECORD_SIZE
        return None

    def state(uid):
        return struct.unpack("<h", con.read(record(uid) + 2, 2))[0]

    def container(uid):
        node = u32(CONTAINERS + 4)
        while node:
            if struct.unpack("<H", con.read(node, 2))[0] == uid:
                return node
            node = u32(node + 0x14)
        return None

    def flag(uid):
        index = uid + 0x79E
        return FLAGS + index // 8, 1 << (index % 8)

    def is_looted(uid):
        addr, mask = flag(uid)
        return int(con.read(addr, 1)[0] & mask != 0)

    def watch(label, frames):
        task = u32(RESOURCES + 0x3AFC)
        last = None
        for _ in range(frames):
            now = bytes(con.read(task, 0x60))
            key = (now[1], now[8:0x18], now[0x1C:0x2C], now[0x40:0x5C])
            if key != last:
                step = struct.unpack("<i", now[8:12])[0]
                write(f"{label} step {step} task {now.hex()} controllable "
                      f"{con.read(u32(GAME_STATE + 8) + 0x252, 2).hex()} resources+4 {u32(RESOURCES + 4):#x}")
                if last is None or last[1][:4] != now[8:12]:
                    shot(f"{label}_step{step}")
                last = key
            F.run(1)
        shot(f"{label}_end")

    def loot(label, uid, sides=SIDES):
        x, y, z = struct.unpack("<3i", con.read(record(uid) + 0x24, 12))
        node = container(uid)
        write(f"{label} pot {uid:#x} state {state(uid)} container {con.read(node, 8).hex()} looted {is_looted(uid)}")
        for side in sides:
            key, dx, dz = side
            spot = (x + int(dx * 4096), y, z + int(dz * 4096))
            con.write(u32(GAME_STATE + 8) + 0x44, struct.pack("<3i", *spot))
            write(f"{label} hero put at {tuple(round(v / 4096, 2) for v in spot)}")
            F.run(4)
            F.hold(0, [key], 3)
            F.run(12)
            shot(f"{label}_{key}")
            con.set_keys(["A"])
            watch(label, 3)
            con.set_keys([])
            watch(label, 60)
            write(f"{label} hero {F.pos3(0)} state {state(uid)} looted {is_looted(uid)}")
            if state(uid):
                watch(label, 240)
                F.close(0)
                F.run(60)
                shot(f"{label}_closed")
                return (side,)
        return ()

    def refill(label, uid, item):
        node = container(uid)
        bits = struct.unpack("<H", con.read(node + 4, 2))[0] & ~0xC
        con.write(node + 2, struct.pack("<HH", item, bits | 8))
        addr, mask = flag(uid)
        con.write(addr, bytes([con.read(addr, 1)[0] & ~mask]))
        con.write(record(uid) + 2, struct.pack("<h", 0))
        write(f"{label} FORCED item {item:#x} in {uid:#x}")

    dqix_flows.boot_all(F)
    dqix_flows.leave_church(F, 0)
    write(f"zone {struct.unpack('<H', con.read(ZONE, 2))[0]} hero {F.pos3(0)}")
    loot("gold", GOLD_POT)
    sides = loot("empty", EMPTY_POT)
    if sides:
        con.write(record(EMPTY_POT) + 2, struct.pack("<h", 0))
        write(f"again FORCED state 0 on {EMPTY_POT:#x}")
        loot("again", EMPTY_POT, sides)
        refill("item", EMPTY_POT, 0x124D)
        loot("item", EMPTY_POT, sides)
        refill("medal", EMPTY_POT, 0x5617)
        loot("medal", EMPTY_POT, sides)
    log.close()
