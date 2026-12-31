import os
import struct

import kitpaths

START = {"save": "saves/story/023 - Master of Nu'un.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b616", "M", "mapswitch"))
GAME_STATE = 0x020F33D8
ZONE_ENTRY = GAME_STATE + 0x3F8
PENDING_NPC = GAME_STATE + 0x7E78
ZONE = 0x020FB3F0
FLAG_MANAGER = 0x02108844
MUSIC_FLAGS = 0x02109BF4 + 0xC8
RESOURCES_SLOT = 0x021D82E4
PI = 0x3244
VISITS = (
    ("grass", 8208, (0.0, 0.92, 3.5), 0x33E, (2,), 0),
    ("ladder", 7901, (-3.6, 1.74, -9.0), 0x344, (16,), 90),
    ("statue", 7101, (0.0, 1.26, -11.0), 0x347, (13, 15), 90),
    ("tower", 9007, (0.01, 0.5, -2.92), 0x34A, (3, 5, 15, 17), 0),
)


class Log:
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        os.makedirs(OUT, exist_ok=True)
        self.out = open(os.path.join(OUT, "run.log"), "w", encoding="utf-8")

    def note(self, text):
        self.out.write(f"f{self.con.frames} {text}\n")
        self.out.flush()

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        name = f"f{self.con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, name))
        self.note(f"shot {name}")

    def number(self, form, addr):
        return struct.unpack(form, bytes(self.con.read(addr, struct.calcsize(form))))[0]

    def u16(self, addr):
        return self.number("<H", addr)

    def u32(self, addr):
        return self.number("<I", addr)


def valid(addr):
    return 0x02000000 <= addr < 0x02400000


def entries(L):
    node, seen = L.u32(ZONE + 0x41C), {}
    while valid(node):
        count, first = L.u32(node + 0x14), L.u32(node + 0x44)
        if L.u32(node) == 0 and valid(first) and count < 200:
            for i in range(count):
                seen.setdefault(L.u16(first + i * 0x70), L.u16(first + i * 0x70 + 2))
            break
        node = L.u32(node + 0x54)
    return seen


def flag(L, index):
    return bool(L.con.read(FLAG_MANAGER + 0x8C + index // 8, 1)[0] >> index % 8 & 1)


def event_state(L):
    task = L.u32(L.u32(RESOURCES_SLOT) + 0x3734)
    return L.u16(task + 0xA) if valid(task) else None


def leader(L):
    return L.u32(GAME_STATE + 8 + 4 * L.u32(GAME_STATE + 0x3AC))


def report(L, tag, index, wanted):
    parts = entries(L)
    shown = " ".join(f"{part}:{parts[part]:#x}" if part in parts else f"{part}:none" for part in wanted)
    features, count = L.u32(ZONE + 0x6C + 0x24), L.u32(ZONE + 0x6C + 0x28)
    bits = [hex(L.u32(features + i * 0x74 + 0x28)) for i in range(min(count, 8))] if valid(features) else []
    L.note(f"{tag} zone {L.u16(ZONE)} flag {index:#x} {flag(L, index)} event {event_state(L)} "
           f"entries {shown} features {bits} pos {L.F.pos3(0)} ladder {L.con.read(leader(L) + 0x26C, 1)[0]}")


def visit(L, tag, zone, place, index, isSet):
    con, byte = L.con, FLAG_MANAGER + 0x8C + index // 8
    old = con.read(byte, 1)[0]
    con.write(byte, bytes([old | 1 << index % 8 if isSet else old & ~(1 << index % 8)]))
    entry = bytearray(0x70)
    struct.pack_into("<H", entry, 0, zone)
    entry[2] = entry[4] = entry[7] = entry[8] = entry[9] = 1
    entry[0xB] = 0xFF
    struct.pack_into("<iiih", entry, 0x10, *(int(v * 4096) for v in place), PI)
    struct.pack_into("<h", entry, 0x1E, -1)
    struct.pack_into("<iiii", entry, 0x20, -1, -1, -1, -1)
    struct.pack_into("<h", entry, 0x6C, -1)
    con.write(ZONE_ENTRY, bytes(entry))
    L.note(f"{tag} FORCED flag {index:#x} = {int(isSet)}, zone entry {zone} at {place}")
    for _ in range(120):
        L.F.run(5)
        if L.u16(ZONE) == zone and L.u16(ZONE_ENTRY + 2) & 1 == 0:
            break
    L.F.run(240)


def play(F):
    import dqix_flows
    L = Log(F)
    dqix_flows.boot_all(F)
    for _ in range(14):
        F.hold(0, ["A"], 4)
        F.run(150)
        if L.u16(ZONE) == 9007 and valid(leader(L)):
            break
    L.note(f"zone {L.u16(ZONE)} entry {bytes(L.con.read(ZONE_ENTRY, 0x20)).hex()}")
    L.note(f"pending npc {bytes(L.con.read(PENDING_NPC, 8)).hex()} music flags {L.con.read(MUSIC_FLAGS, 1)[0]:#x}")
    F.run(300)
    L.shot("quicksave")
    F.close(0)
    for tag, zone, place, index, wanted, walk in VISITS:
        for isSet in (False, True):
            visit(L, tag, zone, place, index, isSet)
            name = f"{tag}{int(isSet)}"
            report(L, name, index, wanted)
            L.shot(name)
            if walk:
                for step in range(4):
                    F.hold(0, ["Up"], walk // 4)
                    report(L, f"{name} up{step}", index, wanted)
                L.shot(f"{name}_up")
                F.run(30)
    L.note("end")
