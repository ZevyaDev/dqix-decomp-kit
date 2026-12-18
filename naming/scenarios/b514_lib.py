import os
import struct

import kitpaths

RESOURCES_SLOT = 0x021D82E4
ZONE = 0x020FB3F0
WATCH = (
    ("mode", 0x9C1, 1), ("step", 0x9C2, 1), ("loading", 0x9C3, 1), ("9c7", 0x9C7, 1), ("779", 0x779, 1),
    ("9b8", 0x9B8, 2), ("9cc", 0x9CC, 4), ("9d0", 0x9D0, 4), ("9f8", 0x9F8, 4), ("a30", 0xA30, 4),
    ("bg", 0x548, 0x10), ("zone", 0xA35, 0x10), ("14", 0x14, 4), ("24", 0x24, 4),
    ("name", 0xBA2, 0x40), ("be4", 0xBE4, 4), ("be8", 0xBE8, 4), ("bec", 0xBEC, 4), ("bf0", 0xBF0, 0x10),
)


def _u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


class Run:
    def __init__(self, F, name):
        self.F, self.con, self.last, self.due, self.hooks = F, F.cons[0], {}, [], {}
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b514", name))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, f"{name}.log"), "w", encoding="utf-8")
        self.orig = F.run
        F.run = self.run

    def display(self):
        res = _u32(self.con, RESOURCES_SLOT)
        if not 0x02000000 <= res < 0x02400000:
            return 0
        return _u32(self.con, res + 0x36D0)

    def maplist(self):
        base = 0x020F33D8 + 0x468
        entries, count = struct.unpack("<II", bytes(self.con.read(base, 8)))
        raw = b"".join(bytes(self.con.read(entries + 0x400 * k, 0x400)) for k in range((count * 16 + 0x3FF) // 0x400))
        with open(os.path.join(self.out, "maplist.bin"), "wb") as fh:
            fh.write(raw[: count * 16])
        self.log.write(f"maplist at {base:#x}: entries {entries:#x} count {count}\n")
        self.log.flush()

    def zone(self):
        return struct.unpack("<H", bytes(self.con.read(ZONE, 2)))[0]

    def poll(self):
        disp = self.display()
        if not 0x02000000 <= disp < 0x02400000:
            return
        res = _u32(self.con, RESOURCES_SLOT)
        bright = struct.unpack("<fii", bytes(self.con.read(res + 0x18, 12)))
        rows = [("zoneid", struct.pack("<H", self.zone()))]
        rows.append(("brightness", struct.pack("<ii", int(bright[0]), bright[1])))
        pointer = _u32(self.con, 0x020FDC50)
        text = bytes(self.con.read(pointer, 0x20)) if 0x02000000 <= pointer < 0x02400000 else b""
        rows.append(("script_name", struct.pack("<I", pointer) + text.split(b"\0")[0]))
        rows += [(tag, bytes(self.con.read(disp + off, size))) for tag, off, size in WATCH]
        step = rows[4][1]
        if self.last.get("step") != step and self.last.get("step") is not None:
            self.shot("step" + str(step[0]))
            if step[0] == 8:
                self.due = [(self.con.frames + d, d) for d in (15, 45, 120)]
        if step[0] in self.hooks and self.last.get("step") != step:
            self.hooks.pop(step[0])(disp)
        for at, d in [x for x in self.due if self.con.frames >= x[0]]:
            self.due.remove((at, d))
            self.shot(f"after8_{d}")
        for tag, raw in rows:
            if self.last.get(tag) != raw:
                self.last[tag] = raw
                shown = raw.split(b"\0")[0].decode("latin1") if tag in ("bg", "zone", "name") else raw.hex()
                if tag == "script_name":
                    shown = "pointer %#x string %s" % (struct.unpack("<I", raw[:4])[0], raw[4:].decode("latin1"))
                if tag == "brightness":
                    shown = "now %d target %d" % struct.unpack("<ii", raw)
                self.log.write(f"f{self.con.frames} +{tag} {shown}\n")
                if tag == "zoneid":
                    record = _u32(self.con, ZONE + 8)
                    self.log.write(f"f{self.con.frames} zone record {record:#x} {bytes(self.con.read(record, 16)).hex()}\n")
        self.log.flush()

    def run(self, frames):
        result = None
        while frames > 0:
            result = self.orig(1)
            frames -= 1
            self.poll()
        return result

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{self.con.frames:05d}_{tag}.png"))
        self.log.write(f"f{self.con.frames} shot {tag}\n")
        self.log.flush()

    def tap(self, key, wait, tag=None):
        self.F.hold(0, [key], 3)
        self.F.run(wait)
        if tag:
            self.shot(tag)

    def taps(self, key, n, wait=20):
        for _ in range(n):
            self.tap(key, wait)

    def open_spells(self):
        self.tap("X", 60, "menu")
        self.tap("Right", 20)
        self.tap("A", 90, "spells_open")
        self.tap("A", 120, "spell_list")

    def zoom(self, downs, tail, tag):
        self.open_spells()
        self.tap("A", 90, "zoom_a")
        self.F.run(60)
        self.taps("Down", downs, 30)
        self.shot(f"{tag}_dest")
        self.tap("A", 90, f"{tag}_destA")
        for i in range(tail):
            self.tap("A", 60)
        self.F.run(600)
        self.shot(f"{tag}_arrived")
