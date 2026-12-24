import os
import struct

import kitpaths

START = {"save": "saves/story/woodus_393hrs.sav"}
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
ARROWS = 0x022A6C28 + 0x4328
EFFECT = 0x021D82FC
OCEAN, NEWID, DECK = 10000, 20007, 5900


class Log:
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "K", "ship"))
        os.makedirs(self.out, exist_ok=True)
        self.fh = open(os.path.join(self.out, "ship.log"), "w", encoding="utf-8")
        self.last = None

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def zone(self):
        return struct.unpack("<H", bytes(self.con.read(ZONE, 2)))[0]

    def object(self, slot):
        p = self.u32(GAME_STATE + slot)
        return p if 0x02000000 <= p < 0x02400000 else None

    def position(self, p):
        return tuple(round(v / 4096, 2) for v in struct.unpack("<3i", bytes(self.con.read(p + 0x44, 12))))

    def state(self):
        parked = bytes(self.con.read(ZONE + 0x2774, 0x15))
        x, y, z, rotation = struct.unpack_from("<4i", parked)
        feature, zone = struct.unpack_from("<hH", parked, 0x10)
        line = [f"zone {self.zone()} parked {x},{y},{z} rotation {rotation:#x} feature {feature} shipZone {zone} atSea {parked[0x14]}",
                f"effect {self.con.read(EFFECT + 0xE, 1)[0]}"]
        camera = self.u32(GAME_STATE + 0x3B0)
        if camera:
            sway = bytes(self.con.read(camera + 0x1F8, 0x10))
            line.append(f"camera {camera:#x} sway {sway[0]} speed {struct.unpack_from('<f', sway, 8)[0]} amplitude {struct.unpack_from('<i', sway, 0xC)[0]:#x}")
        ship = self.object(0x32C)
        if ship:
            b = bytes(self.con.read(ship, 0x160))
            line.append(f"ship +134 {struct.unpack_from('<i', b, 0x134)[0]} +154 {b[0x154]} +158 {b[0x158]} "
                        f"+15d {struct.unpack_from('<b', b, 0x15D)[0]} +15e {struct.unpack_from('<H', b, 0x15E)[0]:#x} "
                        f"motion {b[0xBE]} anim {b[0xC0]} facing {struct.unpack_from('<H', b, 0xAE)[0]:#x} "
                        f"scale {struct.unpack_from('<i', b, 0x5C)[0]:#x}")
        return " | ".join(line)

    def step(self, frames):
        for _ in range(frames):
            self.F.run(1)
            now = self.state()
            if now != self.last:
                self.last = now
                self.fh.write(f"f{self.con.frames} {now}\n")
        self.fh.flush()

    def held(self, tag, keys, frames):
        self.fh.write(f"f{self.con.frames} hold {tag} {keys}\n")
        self.con.set_keys(keys)
        self.step(frames)
        self.con.set_keys([])

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        name = f"f{self.con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(self.out, name))
        ship, hero = self.object(0x32C), self.object(8)
        self.fh.write(f"f{self.con.frames} shot {name} hero {self.position(hero) if hero else None} "
                      f"ship {self.position(ship) if ship else None} | {self.state()}\n")
        self.fh.flush()


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def board(F, L):
    ship = L.position(L.object(0x32C))
    L.con.write(L.object(8) + 0x44, struct.pack("<3i", *(int(v * 4096) for v in (ship[0], 4.0, ship[2] + 6))))
    F.run(40)
    F.move_to(0, ship[0], ship[2], max_steps=20)
    tap(F, "A", 60)
    for _ in range(20):
        if L.zone() == OCEAN:
            break
        F.run(30)
    L.step(300)


def drag(L, start, end, frames):
    L.fh.write(f"f{L.con.frames} drag {start} {end}\n")
    L.con.touch(*start)
    L.step(4)
    L.con.touch(*end)
    L.step(frames)
    L.shot("dragging")
    L.con.touch()
    L.step(20)


def play(F):
    import dqix_flows
    L = Log(F)
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(4):
        tap(F, "A", 60)
    dqix_flows.leave_church(F, 0)
    F.run(300)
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
    board(F, L)
    L.shot("aboard")
    L.held("north", ["Up"], 40)
    L.shot("north")
    L.held("northwest", ["Up", "Left"], 40)
    L.shot("northwest")
    L.step(40)
    L.shot("stopped")
    drag(L, (128, 100), (170, 100), 40)
    drag(L, (128, 100), (131, 100), 20)
    L.held("east", ["Right"], 40)
    for _ in range(20):
        if not L.con.read(L.object(0x32C) + 0x154, 1)[0]:
            break
        L.held("ashore", ["Down"], 20)
    L.step(60)
    L.shot("disembark_prompt")
    tap(F, "A", 30)
    L.step(500)
    L.shot("ashore")
    if L.zone() == NEWID:
        tap(F, "A", 60)
        for _ in range(20):
            if L.zone() == OCEAN:
                break
            F.run(30)
        L.step(300)
        L.shot("aboard_again")
    tap(F, "B", 90)
    L.shot("deck_prompt")
    tap(F, "A", 60)
    L.step(400)
    L.shot("deck")
