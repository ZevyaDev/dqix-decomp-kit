import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M1", "pots"))
ZONE = 0x020FB3F0
CONTAINERS = 0x02108E90
RECORD_SIZE = 0x368


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "pots.log"), "w", encoding="utf-8", newline="\n")

    def records():
        count = con.read(ZONE + 0x476, 1)[0]
        base = struct.unpack("<I", con.read(ZONE + 0x478, 4))[0]
        out = []
        for i in range(count):
            rec = base + i * RECORD_SIZE
            uid, state = struct.unpack("<Hh", con.read(rec, 4))
            x, y, z = (v / 4096 for v in struct.unpack("<3i", con.read(rec + 0x24, 12)))
            out.append((i, rec, uid, state, x, y, z))
        return out

    def containers():
        node = struct.unpack("<I", con.read(CONTAINERS + 4, 4))[0]
        out = []
        while 0x02000000 <= node < 0x02400000 and len(out) < 64:
            uid, item, bits = struct.unpack("<HHH", con.read(node, 6))
            x, y, z = (v / 4096 for v in struct.unpack("<3i", con.read(node + 8, 12)))
            out.append((node, uid, item, (bits >> 2) & 3, (bits >> 4) & 7, x, y, z))
            node = struct.unpack("<I", con.read(node + 0x14, 4))[0]
        return out

    def note(label):
        x, z = F.pos(0)
        log.write(f"f{con.frames} {label} hero ({x:.2f}, {z:.2f})\n")
        for i, rec, uid, state, rx, ry, rz in records():
            log.write(f"  record #{i} {rec:08x} id {uid:#x} state {state} at ({rx:.2f}, {ry:.2f}, {rz:.2f})\n")
        log.flush()

    def shot(label):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{label}.png"))
        note(label)

    def try_break(label, face):
        F.hold(0, [face], 2)
        F.run(10)
        shot(f"{label}_at")
        before = [r[3] for r in records()]
        F.hold(0, ["A"], 3)
        F.run(30)
        shot(f"{label}_pressed")
        if [r[3] for r in records()] != before:
            F.run(90)
            shot(f"{label}_broken")
            for _ in range(4):
                F.hold(0, ["A"], 3)
                F.run(60)
            shot(f"{label}_closed")
            return True
        F.close(0)
        return False

    dqix_flows.boot_all(F)
    dqix_flows.leave_church(F, 0)
    shot("outside")
    for node, uid, item, loot, kind, x, y, z in containers():
        log.write(f"  container {node:08x} id {uid:#x} item {item:#x} lootType {loot} containerType {kind} "
                  f"at ({x:.2f}, {y:.2f}, {z:.2f})\n")
    target = [r for r in records() if r[2] == 0x124]
    if not target:
        log.close()
        return
    tx, tz = target[0][4], target[0][6]
    F.walk(0, ["Right"], lambda p: p[0] > tx + 3.5)
    F.walk(0, ["Up"], lambda p: p[1] < tz)
    F.move_to(0, tx=tx + 1.0)
    F.move_to(0, tz=tz)
    if try_break("east", "Left"):
        log.close()
        return
    dqix_flows.leave_church(F, 0) if F.pos(0)[1] < -10 else None
    F.walk(0, ["Down"], lambda p: p[1] > 2.0)
    F.walk(0, ["Left"], lambda p: p[0] < tx - 3.5)
    F.walk(0, ["Up"], lambda p: p[1] < tz)
    F.move_to(0, tx=tx - 1.0)
    F.move_to(0, tz=tz)
    try_break("west", "Right")
    log.close()
