import os
import struct

import kitpaths

GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
LADDER = 0x26C
GLOBAL_FLAGS = 0x02114E04


class Run:
    def __init__(self, F, name):
        self.F, self.con = F, F.cons[0]
        self.name = name
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b507", name))
        os.makedirs(self.out, exist_ok=True)
        self.seen = set()
        self.entry = b""
        self.fh = open(os.path.join(self.out, f"{name}.log"), "w", encoding="utf-8", newline="\n")

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def hero(self):
        return self.u32(GAME_STATE + 8 + self.u32(GAME_STATE + 0x3AC) * 4)

    def map_name(self):
        zone = self.u32(ZONE + 8)
        if not zone:
            return ""
        return bytes(self.con.read(zone + 5, 7)).split(b"\0")[0].decode("latin-1")

    def on_ladder(self):
        return self.con.read(self.hero() + LADDER, 1)[0]

    def write(self, line):
        self.fh.write(line + "\n")
        self.fh.flush()

    def words(self, addr, count):
        return " ".join(f"{w:08x}" for w in struct.unpack(f"<{count}I", bytes(self.con.read(addr, count * 4))))

    def line(self, tag):
        c = self.con
        h = self.hero()
        ladder = bytes(c.read(h + LADDER, 0x64))
        head = " ".join(f"+{o:x}:{v}" for o, v in (
            (0, f"{ladder[0]:02x}"), (1, f"{ladder[1]:02x}"), (2, f"{ladder[2]:02x}"), (3, f"{ladder[3]:02x}"),
            (4, f"{struct.unpack_from('<H', ladder, 4)[0]:04x}"), (6, f"{struct.unpack_from('<H', ladder, 6)[0]:04x}"),
            (8, f"{struct.unpack_from('<H', ladder, 8)[0]:04x}"), (0xa, f"{struct.unpack_from('<H', ladder, 0xa)[0]:04x}")))
        vecs = " ".join(f"+{o:x}:[{self.words(h + LADDER + o, 3)}]" for o in (0xc, 0x18, 0x24, 0x30, 0x3c))
        tail = " ".join(f"+{o:x}:{struct.unpack_from('<I', ladder, o)[0]:08x}" for o in (0x48, 0x4c, 0x58, 0x5c, 0x60))
        tail2 = f"+50:{struct.unpack_from('<H', ladder, 0x50)[0]:04x} +52:{ladder[0x52]:02x} +53:{ladder[0x53]:02x} +54:{ladder[0x54]:02x}"
        self.write(f"f{c.frames} {tag} map {self.map_name()} hero {h:08x} ladder {head} {vecs} {tail2} {tail} "
                   f"pos [{self.words(h + 0x44, 3)}] "
                   f"anim {c.read(h + 0x18, 1)[0]:02x} time [{self.words(h + 0x1c, 3)}] "
                   f"facing {struct.unpack('<H', bytes(c.read(h + 0xae, 2)))[0]:04x} "
                   f"movespeed {struct.unpack('<H', bytes(c.read(h + 0xb2, 2)))[0]:04x} "
                   f"motion {c.read(h + 0xbe, 1)[0]:02x} flags_e0 {c.read(h + 0xe0, 1)[0]:02x} "
                   f"leader {c.read(h + 0x1ca, 1)[0]:02x} control {c.read(h + 0x252, 1)[0]:02x}{c.read(h + 0x253, 1)[0]:02x} "
                   f"global {self.u32(GLOBAL_FLAGS):08x} "
                   f"arrow {bytes(c.read(self.u32(self.u32(GAME_STATE) + 0x4328) + 0x220, 4)).hex()}")
        entry = bytes(c.read(GAME_STATE + 0x3F8, 0x70))
        if entry != self.entry:
            self.entry = entry
            self.write(f"f{c.frames} entry {self.words(GAME_STATE + 0x3F8, 28)}")
        if ladder[0]:
            for name, off in (("bottom", 0x58), ("top", 0x5c)):
                ptr = struct.unpack_from("<I", ladder, off)[0]
                if ptr and (name, ptr) not in self.seen:
                    self.seen.add((name, ptr))
                    self.write(f"f{c.frames} feature {name} {ptr:08x} words {self.words(ptr, 29)}")

    def hold(self, keys, frames, every=2):
        for _ in range(frames // every):
            self.F.hold(0, keys, every)
            self.line("+".join(keys) or "none")

    def idle(self, frames, every=2):
        for _ in range(frames // every):
            self.F.run(every)
            self.line("none")

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{self.con.frames:05d}_{tag}.png"))

    def climb(self, key, start, end, limit=120, tag=None):
        if self.map_name() != start:
            raise RuntimeError(f"ladder: on {self.map_name()}, not {start}")
        seen = False
        for _ in range(limit):
            self.hold([key], 4)
            seen = seen or self.on_ladder() != 0
            if seen and self.on_ladder() == 0 and self.map_name() == end:
                self.idle(30)
                return
        raise RuntimeError(f"ladder: {key} from {start} never reached {end} (climbed: {seen})")

    def pos(self):
        h = self.hero()
        return tuple(v / 4096 for v in struct.unpack("<3i", bytes(self.con.read(h + 0x44, 12))))

    def goto(self, tx, tz, tol=0.4, steps=200):
        stuck = 0
        for _ in range(steps):
            x, y, z = self.pos()
            keys = []
            if abs(x - tx) > tol:
                keys.append("Right" if x < tx else "Left")
            if abs(z - tz) > tol:
                keys.append("Down" if z < tz else "Up")
            if not keys:
                return True
            self.hold(keys, 4)
            nx, ny, nz = self.pos()
            stuck = stuck + 1 if abs(nx - x) + abs(nz - z) < 0.05 else 0
            if stuck >= 5:
                return False
        return False

    def phase(self):
        return self.con.read(self.hero() + LADDER + 1, 1)[0]

    def touch_drag(self, x, y0, y1, frames):
        for _ in range(4):
            self.con.touch(x, y0)
            self.F.run(2)
            self.line("touch")
        for _ in range(frames // 2):
            self.con.touch(x, y1)
            self.F.run(2)
            self.line("touch")
        self.con.touch()
        self.line("release")

    def enter(self, key, limit=60):
        for _ in range(limit):
            self.hold([key], 2)
            if self.on_ladder() and self.phase() == 2:
                return
        raise RuntimeError(f"ladder: {key} never reached phase 2")
