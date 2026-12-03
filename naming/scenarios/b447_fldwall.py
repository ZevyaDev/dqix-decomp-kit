"""Field monster walking into a wall. b444_fldalert's flee run (states/field_battle.mst, Western Stornway:
the C8_battle_defend battle, the leader walks to the front of a wandering monster, it notices her (state
10) and runs (state 6)), same monster log every 2 frames and screenshots. The monster that ran is then
followed: its next walk (state 2, entered from state 1 after the flight) is the one the game lets collide
with walls (the walk enter clears Object3D flag 0x80 when the previous state was 4, 5 or 6). While that
walk lasts, its target position +0x158/+0x160 (x/z) is poked every B447_TURN (default 900) frames to a
point 60 units from it, turning 90 degrees each time (north (-z) first, then west, east, south), until its +0x17C reads 1 or
B447_FRAMES (default 3600) frames pass; then 300 more frames. An extra 'wall' line per step logs that
monster's Object3D flags +0x6C, byte +0xE0, +0x158/+0x160, +0x17C, state and position.
Output in names/b447/fldwall/ (fldwall.log, f<frame>.png). Memory written: the target x/z words only."""
import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["B444_SET"] = "flee"
_spec = importlib.util.spec_from_file_location("b444_fldalert", os.path.join(HERE, "b444_fldalert.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

START = A.START
OUT = A.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b447", "fldwall"))
TURN = int(os.environ.get("B447_TURN", "900"))
FRAMES = int(os.environ.get("B447_FRAMES", "3600"))
DIRS = [(0, -1), (-1, 0), (1, 0), (0, 1)]


def wall_line(con, log, idx):
    obj = struct.unpack("<I", con.read(A.OBJECTS + idx * 4, 4))[0]
    raw = con.read(obj, 0x188)
    state = struct.unpack_from("<i", raw, 0x130)[0]
    x, y, z = struct.unpack_from("<iii", raw, 0x44)
    tx, _, tz = struct.unpack_from("<iii", raw, 0x158)
    flags = struct.unpack_from("<I", raw, 0x6C)[0]
    log.write(f"f{con.frames} wall obj {idx:#x} state {state} flags {flags:#x} (0x80 {int(bool(flags & 0x80))}) "
              f"+e0 {raw[0xe0]:#x} +17c {raw[0x17c]} +158 ({tx / 4096:.2f}, {tz / 4096:.2f}) "
              f"pos ({x / 4096:.2f}, {y / 4096:.2f}, {z / 4096:.2f})\n")
    return obj, state, x, z, raw[0x17c]


def play(F):
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    with open(os.path.join(OUT, "fldwall.log"), "w", encoding="utf-8") as log:
        G = A.Logged(F, log)
        G.dump()
        A.load("C8_battle_defend").play(G)
        log.write(f"f{con.frames} C8 battle over\n")
        G.hold(0, ["Right"], 30)
        for _ in range(1500):
            if G.alerted() or G.battle():
                break
            best = G.goal()
            if best is None:
                G.run(2)
                continue
            G.step_to(*best[2])
        idx = next((i for i, m in G.monsters.items() if m[1] == 10), None)
        log.write(f"f{con.frames} alerted obj {idx if idx is None else hex(idx)}\n")
        if idx is None:
            return
        seen = []
        for _ in range(1500):
            G.run(2)
            state = wall_line(con, log, idx)[1]
            if not seen or seen[-1] != state:
                seen.append(state)
            if seen[-3:] == [6, 1, 2]:
                break
        log.write(f"f{con.frames} states {seen}\n")
        turns = 0
        for step in range(FRAMES // 2):
            obj, state, x, z, wall = wall_line(con, log, idx)
            if wall or state != 2:
                log.write(f"f{con.frames} stop: state {state} +17c {wall}\n")
                A.shot(con, f"f{con.frames}_stop.png")
                break
            if step % (TURN // 2) == 0:
                dx, dz = DIRS[turns % 4]
                turns += 1
                tx, tz = int(x + dx * 60 * 4096), int(z + dz * 60 * 4096)
                con.write(obj + 0x158, struct.pack("<i", tx))
                con.write(obj + 0x160, struct.pack("<i", tz))
                log.write(f"f{con.frames} poke obj {idx:#x} target -> ({tx / 4096:.2f}, {tz / 4096:.2f})\n")
                A.shot(con, f"f{con.frames}_poke.png")
            G.run(2)
        for _ in range(150):
            G.run(2)
            wall_line(con, log, idx)
