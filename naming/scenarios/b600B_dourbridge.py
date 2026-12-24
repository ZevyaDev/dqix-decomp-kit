import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("b600B_lib", os.path.join(os.path.dirname(__file__), "b600B_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
NPC_MANAGER = 0x021075F4
QUEST_STATES = 0x02108844 + 0x2CC
HERO = 0x0210A134
COLLECTOR = 23


def quest(R, quest_id):
    byte = R.con.read(QUEST_STATES + quest_id // 2, 1)[0]
    return (byte >> 4 if quest_id & 1 else byte) & 3


def npcs(R):
    for slot in range(R.con.read(NPC_MANAGER + 0x8C, 1)[0]):
        npc = R.u32(NPC_MANAGER + 0xC + 4 * slot)
        if not 0x02000000 <= npc < 0x02400000:
            continue
        record, placement = R.u32(npc + 8), R.u32(npc + 0xC)
        x, y, z = struct.unpack("<3i", bytes(R.con.read(placement + 0x10, 12)))
        yield struct.unpack("<H", bytes(R.con.read(record, 2)))[0], x / 4096, y / 4096, z / 4096


def pos(R):
    return tuple(v / 4096 for v in struct.unpack("<3i", bytes(R.con.read(HERO, 12))))


def goto(R, tx, tz, tol=0.4, steps=250):
    stuck = 0
    for _ in range(steps):
        x, _, z = pos(R)
        keys = ["Right" if x < tx else "Left"] if abs(x - tx) > tol else []
        keys += ["Down" if z < tz else "Up"] if abs(z - tz) > tol else []
        if not keys:
            return True
        R.F.hold(0, keys, 4)
        nx, _, nz = pos(R)
        stuck = stuck + 1 if abs(nx - x) + abs(nz - z) < 0.05 else 0
        if stuck >= 5:
            return False
    return False


def play(F):
    import dqix_flows
    R = L.Run(F, "dourbridge")
    dqix_flows.boot_all(F)
    F.run(300)
    dqix_flows.leave_church(F, 0)
    F.run(120)
    R.note(f"quests 38 {quest(R, 38)} 39 {quest(R, 39)}")
    R.press("X", 60)
    R.press("Right", 20)
    R.press("A", 90, "spells")
    R.press("A", 120, "caster")
    R.press("A", 150, "list")
    R.press("Right", 60, "page")
    R.press("Down", 30, "dest")
    R.press("A", 90, "destA")
    for _ in range(2):
        R.press("A", 60, "go")
    F.run(700)
    R.shot("arrived")
    R.note(f"hero {pos(R)}")
    rows = list(npcs(R))
    for row in rows:
        R.note("npc %d at (%.2f, %.2f, %.2f)" % row)
    R.con.save_state(os.path.join(R.out, "dourbridge.mst"))
    target = [row for row in rows if row[0] == COLLECTOR]
    if not target:
        return
    x, z = target[0][1], target[0][3]
    R.note(f"reached {goto(R, x, z + 1.0)} hero {pos(R)}")
    R.shot("near")
    F.hold(0, ["Up"], 6)
    F.run(20)
    for i in range(14):
        R.trace(90, ["A"], f"talk{i}")
        R.note(f"quest 38 {quest(R, 38)}")
