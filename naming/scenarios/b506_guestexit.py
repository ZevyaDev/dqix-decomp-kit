import os
import shutil
import struct
import tempfile

import kitpaths

START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}
PLAY = kitpaths.PLAY
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b506", "guestexit"))
os.makedirs(OUT, exist_ok=True)
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
BATTLE = 0x02114E04
RESOURCES_SLOT = 0x021D82E4
GROTTO = 0x020F97BC
ZONE_ENTRY = GAME_STATE + 0x3F8
GUEST, HOST = 0, 1
WATCH = int(os.environ.get("B506_WATCH", "45"))


class Run:
    def __init__(self, F):
        self.F = F
        os.makedirs(OUT, exist_ok=True)
        self.log = open(os.path.join(OUT, "guestexit.log"), "w", encoding="utf-8")
        self.last = None

    def con(self, who):
        return self.F.cons[who]

    def note(self, text):
        g, h = self.F.cons
        self.log.write(f"g{g.frames} h{h.frames} gz{self.zone(GUEST)} hz{self.zone(HOST)} {text}\n")
        self.log.flush()

    def zone(self, who):
        return struct.unpack("<H", self.con(who).read(ZONE, 2))[0]

    def hero(self, who):
        c = self.con(who)
        index = 3 if who == GUEST else 0
        obj = struct.unpack("<I", c.read(GAME_STATE + 8 + 4 * index, 4))[0]
        return (struct.unpack("<i", c.read(obj + 0x44, 4))[0] / 4096,
                struct.unpack("<i", c.read(obj + 0x4C, 4))[0] / 4096)

    def shot(self, who, tag):
        from PIL import Image
        px = bytes(self.con(who).screen())
        name = f"{'g' if who == GUEST else 'h'}{self.con(who).frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, name))
        self.log.write(f"shot {name}\n")
        self.log.flush()

    def in_battle(self, who):
        return self.con(who).read(BATTLE, 1)[0] != 0

    def press(self, who, key, hold=10, wait=0):
        self.F.hold(who, [key], hold)
        if wait:
            self.F.run(wait)

    def fight(self, who):
        self.note(f"battle on {'guest' if who == GUEST else 'host'} at {self.hero(who)}")
        for i in range(90):
            if i > 3 and not self.in_battle(who):
                self.F.run(100)
                if not self.in_battle(who):
                    break
            self.press(who, "A", 10, 20)
        self.note(f"battle over, hero {self.hero(who)}")

    def step(self, who, keys, n=1):
        for _ in range(n):
            self.F.hold(who, keys, 10)
            if self.in_battle(who):
                self.fight(who)

    def cam(self, who, tx=None, tz=None, tol=0.6, maxn=80, stop_zone=False):
        zone0 = self.zone(who)
        stuck = 0
        for _ in range(maxn):
            x, z = self.F.pos(who)
            keys = []
            if tx is not None and abs(x - tx) > tol:
                keys.append("Right" if x < tx else "Left")
            if tz is not None and abs(z - tz) > tol:
                keys.append("Down" if z < tz else "Up")
            if not keys:
                return True
            self.F.hold(who, keys, 10)
            if stop_zone and self.zone(who) != zone0:
                return True
            nx, nz = self.F.pos(who)
            stuck = stuck + 1 if abs(nx - x) + abs(nz - z) < 0.1 else 0
            if stuck >= 3:
                return False
        return False

    def toward(self, who, tx, tz, tol=1.0, maxn=40):
        stuck = 0
        for _ in range(maxn):
            x, z = self.hero(who)
            keys = []
            if abs(x - tx) > tol:
                keys.append("Right" if x < tx else "Left")
            if abs(z - tz) > tol:
                keys.append("Down" if z < tz else "Up")
            if not keys:
                return True
            self.step(who, keys)
            nx, nz = self.hero(who)
            stuck = stuck + 1 if abs(nx - x) + abs(nz - z) < 0.1 else 0
            if stuck >= 3:
                return False
        return False

    def staircase(self, who, tx, tz, maxn=14):
        for i in range(maxn):
            x, z = self.hero(who)
            if x <= tx + 0.6 and z <= tz + 0.6:
                return
            if i == 0:
                self.step(who, ["Up", "Left"])
            if x > tx + 0.6:
                self.step(who, ["Left"])
            if z > tz + 0.6:
                self.step(who, ["Up"])

    def leave_inn(self, who):
        self.cam(who, tz=12.0, tol=0.5)
        self.cam(who, tx=0.0, tol=0.5)
        self.cam(who, tz=60, stop_zone=True)
        self.F.run(200)
        self.cam(who, tz=35.4, tol=0.5)
        self.cam(who, tx=0.2, tol=0.4)
        self.cam(who, tz=60, stop_zone=True)
        self.F.run(200)
        self.note(f"{'guest' if who == GUEST else 'host'} in the field at {self.hero(who)}")

    def ridge_to_cave(self, who):
        self.step(who, ["Up", "Left"])
        self.step(who, ["Up"], 2)
        self.staircase(who, -66.3, -26.8)
        self.note(f"{'guest' if who == GUEST else 'host'} at the cave mouth {self.hero(who)}")

    def host_sets_out(self):
        F = self.F
        for key, wait in (("X", 30), ("A", 30), ("Down", 10), ("Down", 10), ("A", 200)):
            F.hold(HOST, [key], 3)
            F.run(wait)
        for _ in range(4):
            F.hold(HOST, ["Right"], 3)
            F.run(15)
        for _ in range(7):
            F.hold(HOST, ["Down"], 3)
            F.run(10)
        F.hold(HOST, ["A"], 3)
        F.run(60)
        self.shot(HOST, "map_menu")
        F.hold(HOST, ["A"], 3)
        F.run(120)
        self.shot(HOST, "set_out")
        for wait in (40, 40, 40, 40, 60):
            F.hold(HOST, ["B"], 3)
            F.run(wait)

    def host_route(self):
        self.leave_inn(HOST)
        self.toward(HOST, -60, -5)
        self.step(HOST, ["Up"], 12)
        self.step(HOST, ["Up", "Left"], 10)
        self.step(HOST, ["Up"], 13)
        self.ridge_to_cave(HOST)

    def guest_route(self):
        self.leave_inn(GUEST)
        self.step(GUEST, ["Left", "Down"], 9)
        self.step(GUEST, ["Left"], 8)
        self.step(GUEST, ["Left"], 6)
        self.step(GUEST, ["Up", "Left"], 10)
        self.step(GUEST, ["Up"], 13)
        self.ridge_to_cave(GUEST)

    def node(self):
        resources = struct.unpack("<I", self.con(GUEST).read(RESOURCES_SLOT, 4))[0]
        node = struct.unpack("<I", self.con(GUEST).read(resources + 0x3CA4, 4))[0]
        raw = bytes(self.con(GUEST).read(node, 0x4A))
        return node, raw

    def dump(self, tag):
        c = self.con(GUEST)
        self.note(f"{tag}: grotto +0 {bytes(c.read(GROTTO, 0x20)).hex()} +6c {bytes(c.read(GROTTO + 0x6C, 0x1C)).hex()}")
        self.note(f"{tag}: zone entry {bytes(c.read(ZONE_ENTRY, 0x70)).hex()}")
        self.note(f"{tag}: host grotto +0 {bytes(self.con(HOST).read(GROTTO, 0x20)).hex()}")
        self.note(f"{tag}: hub task {self.node()[1].hex()}")

    def watch(self, steps):
        for i in range(steps):
            self.F.run(10)
            node, raw = self.node()
            key = (raw[:4], struct.unpack("<i", raw[8:12])[0])
            if raw != self.last:
                step_changed = self.last is None or struct.unpack("<i", self.last[8:12])[0] != key[1]
                self.last = raw
                resources = struct.unpack("<I", self.con(GUEST).read(RESOURCES_SLOT, 4))[0]
                self.note(f"hub task {node:#x} {raw.hex()} step {key[1]} counter {struct.unpack('<i', raw[12:16])[0]} "
                          f"queue {struct.unpack('<I', self.con(GUEST).read(resources + 0x36FC, 4))[0]:#x}")
                if step_changed:
                    self.shot(GUEST, f"step{key[1]}")
                    self.dump(f"hub step {key[1]}")
            if i % 6 == 0:
                self.shot(GUEST, f"w{i:03d}")

def play(F):
    from melonds_mcp.native import Console

    work = tempfile.mkdtemp(prefix="dyn_host_")
    host = Console(nickname="NamingHost")
    try:
        save = os.path.join(work, "host.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "host.sav"), save)
        host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        host.load_state(os.path.join(PLAY, "states", "mp_joined.0.mst"))
        F.cons.append(host)
        R = Run(F)
        F.run(30)
        R.host_sets_out()
        R.host_route()
        R.press(HOST, "A", 10, 100)
        R.press(HOST, "A", 10, 100)
        R.note("host entered the grotto")
        R.shot(HOST, "host_in")
        R.guest_route()
        R.dump("guest at the cave mouth")
        R.press(GUEST, "A", 10, 100)
        R.note("guest entered the grotto")
        R.dump("guest in the grotto")
        R.shot(GUEST, "guest_in")
        R.step(HOST, ["Up"], 6)
        R.note("host left the grotto")
        R.press(GUEST, "A", 10, 100)
        R.press(HOST, "Y", 3, 270)
        R.shot(HOST, "put_away_question")
        R.press(HOST, "A", 10, 80)
        R.press(HOST, "A", 10, 0)
        R.watch(WATCH)
        R.dump("after the hub")
        R.note(f"guest hero {R.hero(GUEST)}")
        R.shot(HOST, "end")
    finally:
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
