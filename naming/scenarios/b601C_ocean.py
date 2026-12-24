import os
import struct

import kitpaths

START = {"save": "saves/story/woodus_393hrs.sav"}
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
RESOURCES = 0x022A6C28
OCEAN, NEWID = 10000, 20007
SPOTS = ((0, 6), (0, 10), (0, 15), (6, 0), (-6, 0), (10, 5), (-10, 5), (0, -6))


class Log:
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "C", "ocean"))
        os.makedirs(self.out, exist_ok=True)
        self.fh = open(os.path.join(self.out, "ocean.log"), "w", encoding="utf-8")

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def s32(self, addr):
        return struct.unpack("<i", bytes(self.con.read(addr, 4)))[0]

    def u16(self, addr):
        return struct.unpack("<H", bytes(self.con.read(addr, 2)))[0]

    def zone(self):
        return self.u16(ZONE)

    def ship(self):
        p = self.u32(GAME_STATE + 0x32C)
        if not 0x02000000 <= p < 0x02400000:
            return None
        return tuple(v / 4096 for v in struct.unpack("<3i", bytes(self.con.read(p + 0x44, 12))))

    def head(self):
        node = self.u32(self.u32(RESOURCES + 0x36FC))
        return self.con.read(node, 1)[0] if 0x02000000 <= node < 0x02400000 else None

    def note(self, tag):
        self.fh.write(
            f"f{self.con.frames} {tag} zone {self.zone()} hero {self.F.pos3(0)} ship {self.ship()} "
            f"shipZone {self.u16(ZONE + 0x2786)} shipFeature {self.u16(ZONE + 0x2784)} "
            f"atSea {self.con.read(ZONE + 0x2788, 1)[0]} steps {self.s32(ZONE + 0x2794)} "
            f"battleId {self.u16(self.u32(RESOURCES + 0x3718) + 0x24)} head {self.head()}\n")
        self.fh.flush()

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{self.con.frames:05d}_{tag}.png"))
        self.note(f"shot {tag}")


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    import dqix_flows
    L = Log(F)
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(4):
        tap(F, "A", 60)
    dqix_flows.leave_church(F, 0)
    F.run(300)
    L.note("outside")
    for key, wait in (("X", 60), ("Right", 20), ("A", 90), ("A", 120), ("A", 120)):
        tap(F, key, wait)
    for _ in range(4):
        tap(F, "Down", 20)
    for _ in range(5):
        tap(F, "A", 60)
    for _ in range(30):
        if L.zone() == NEWID:
            break
        F.run(60)
    F.run(300)
    L.shot("newid")
    for n, (dx, dz) in enumerate(SPOTS):
        ship = L.ship()
        if ship is None or L.zone() != NEWID:
            break
        spot = (ship[0] + dx, 4.0, ship[2] + dz)
        L.con.write(L.u32(GAME_STATE + 8) + 0x44, struct.pack("<3i", *(int(v * 4096) for v in spot)))
        F.run(40)
        L.shot(f"spot{n}")
        F.move_to(0, ship[0], ship[2], max_steps=20)
        tap(F, "A", 60)
        L.shot(f"board{n}")
    F.run(400)
    L.shot("aboard")
    keys = ("Up", "Left", "Down", "Right")
    for n in range(240):
        if L.zone() != OCEAN or L.head() is not None:
            break
        F.hold(0, [keys[n // 20 % 4]], 20)
        L.note(f"sail {n}")
    L.shot("stopped")
    F.run(300)
    L.shot("end")
