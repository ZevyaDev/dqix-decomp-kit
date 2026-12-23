import os
import struct

import kitpaths

MENU = 0x02388BAC


class Run:
    def __init__(self, F, name, menu=MENU):
        self.F, self.con = F, F.cons[0]
        self.menu = menu
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b513", name))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, f"{name}.log"), "w", encoding="utf-8")

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{self.con.frames:05d}_{tag}.png"))
        self.state(tag + " (png)")

    def facts(self, tag):
        con = self.con
        res = _u32(con, 0x021D82E4)
        node = _u32(con, res + 0x3BA8) if 0x02000000 <= res < 0x02400000 else 0
        line = f"f{con.frames} {tag}: node {node:#x}"
        if 0x02000000 <= node < 0x02400000:
            line += f" bytes {bytes(con.read(node, 0x10)).hex()} data {_u32(con, node + 8):#x}"
        pit = bytes(con.read(GAME_STATE + 0x74DE, 8)).hex()
        member = _u32(con, GAME_STATE + 8)
        pos = struct.unpack("<3i", bytes(con.read(member + 0x44, 12))) if 0x02000000 <= member < 0x02400000 else ()
        zone = _u32(con, 0x020FB3F8)
        entry = bytes(con.read(zone, 16)).hex() if 0x02000000 <= zone < 0x02400000 else ""
        line += f" pit0 {pit} member0 pos {pos} zone {struct.unpack('<H', bytes(con.read(0x020FB3F0, 2)))[0]:#x} entry {entry}\n"
        self.log.write(line)
        self.log.flush()

    def state(self, tag):
        self.facts(tag)
        u = lambda off, n: bytes(self.con.read(self.menu + off, n))
        w = struct.unpack("<iii", u(0x1BB8, 12))
        act = struct.unpack("<hhh", u(0x1C26, 6))
        who = tuple(struct.unpack("<bb", u(0x1C20, 2)))
        after = struct.unpack("<hB", u(0x2488, 3))
        counts = struct.unpack("<ii", u(0x2490, 8))
        self.log.write(
            f"f{self.con.frames} {tag}: windowId/next/step {w} caster/target {who} action/msg/msg2 {act} "
            f"after msg/flag {after} counts {counts} +1c31 {u(0x1C31, 1)[0]}\n")
        self.log.flush()

    def tap(self, key, wait, tag=None):
        self.F.hold(0, [key], 3)
        self.state(f"key {key}")
        self.F.run(wait)
        if tag:
            self.shot(tag)
        else:
            self.state(f"after {key}")

    def taps(self, key, n, wait=20):
        for _ in range(n):
            self.tap(key, wait)

    def advance(self, n, wait=60, tag="advance"):
        for i in range(n):
            self.tap("A", wait, f"{tag}{i}")

    def open_spells(self, member_downs=0):
        self.tap("X", 60, "menu")
        self.tap("Right", 20)
        self.tap("A", 90, "spells_open")
        self.taps("Down", member_downs, 20)
        self.tap("A", 120, "spell_list")

    def pick(self, page, row, tag):
        for _ in range(page):
            self.tap("Right", 40)
        self.taps("Down", row, 25)
        self.shot(f"{tag}_cursor")
        self.tap("A", 90, f"{tag}_a")

    def note_row(self, tag):
        act = struct.unpack("<h", bytes(self.con.read(MENU + 0x1C26, 2)))[0]
        self.log.write(f"f{self.con.frames} {tag}: +1c26 {act:#x}\n")
        self.log.flush()


class Host:
    def __init__(self, F):
        self.F = F

    def __enter__(self):
        import shutil
        import tempfile

        from melonds_mcp.native import Console

        self.work = tempfile.mkdtemp(prefix="dyn_host_")
        self.host = Console(nickname="NamingHost")
        save = os.path.join(self.work, "host.sav")
        shutil.copyfile(os.path.join(kitpaths.PLAY, "states", "host.sav"), save)
        self.host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        self.host.load_state(os.path.join(kitpaths.PLAY, "states", "mp_joined.0.mst"))
        self.F.cons.append(self.host)
        self.orig = self.F.run

        def run(frames):
            result = None
            while frames > 0:
                n = min(10, frames)
                result = self.orig(n)
                frames -= n
            return result

        self.F.run = run
        return self

    def __exit__(self, *exc):
        import shutil

        self.F.run = self.orig
        if self.host in self.F.cons:
            self.F.cons.remove(self.host)
        self.host.close()
        shutil.rmtree(self.work, ignore_errors=True)


GAME_STATE = 0x020F33D8


def _u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def record(con, index):
    return _u32(con, _u32(con, GAME_STATE + 8 + 4 * index) + 0x130)


def redig(F, name, keys):
    R = Run(F, name, 0x02388B9C)
    F.run(30)
    R.open_spells(0)
    R.pick(1, 0, "pitfall1")
    for i in range(3):
        R.tap("A", 60, f"first{i}")
    R.F.run(30)
    R.shot("dug")
    R.open_spells(0)
    R.pick(1, 0, "pitfall2")
    R.F.run(30)
    R.shot("ask")
    for i, key in enumerate(keys):
        R.tap(key, 40, f"answer{i}")
    for i in range(6):
        R.tap("A", 60, f"second{i}")
    R.F.run(100)
    R.shot("end")


def town(F, name, downs, tail, walk=0):
    R = Run(F, name, 0x02388B9C)
    F.run(10)
    R.open_spells(0)
    R.pick(0, 0, "zoom")
    R.F.run(60)
    R.shot("zoomlist")
    R.taps("Down", downs, 30)
    R.shot("dest")
    R.tap("A", 90, "destA")
    for i in range(tail):
        R.tap("A", 60, f"z{i}")
    R.F.run(600)
    R.shot("arrived")
    R.F.run(120)
    R.shot("arrived2")
    for i in range(walk):
        R.F.hold(0, ["Up"], 60)
        R.shot(f"walk{i}")
    R.F.run(120)
    R.open_spells(0)
    R.pick(1, 0, "pitfall")
    for i in range(6):
        R.tap("A", 60, f"p{i}")
    R.F.run(120)
    R.shot("end")


def maplist(F, name):
    R = Run(F, name, 0x02388B9C)
    F.run(30)
    con = F.cons[0]
    base = GAME_STATE + 0x468
    entries, count = struct.unpack("<II", bytes(con.read(base, 8)))
    R.log.write(f"maplist at {base:#x}: entries {entries:#x} count {count}\n")
    raw = b"".join(bytes(con.read(entries + 0x400 * k, 0x400)) for k in range((count * 16 + 0x3FF) // 0x400))
    with open(os.path.join(R.out, "maplist.bin"), "wb") as fh:
        fh.write(raw[: count * 16])
    zone = struct.unpack("<HHI", bytes(con.read(0x020FB3F0, 8)))
    R.log.write(f"zone3D +0 {zone[0]:#x} +2 {zone[1]:#x} +4 {zone[2]:#x} +8 {_u32(con, 0x020FB3F8):#x}\n")
    R.log.flush()
