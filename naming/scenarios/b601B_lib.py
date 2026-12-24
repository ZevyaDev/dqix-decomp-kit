import os
import struct

import kitpaths

RESOURCES_SLOT = 0x021D82E4


def in_ram(addr):
    return 0x02000000 <= addr < 0x02400000


class Watch:
    def __init__(self, F, name, fields, shots=()):
        self.F, self.con, self.fields, self.shots = F, F.cons[0], fields, shots
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "B", name))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, name + ".log"), "w", encoding="utf-8", newline="\n")
        self.last = {}
        self.plain = F.run
        F.run = self.run

    def word(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def shot(self, tag):
        from PIL import Image
        Image.frombuffer("RGBA", (256, 384), bytes(self.con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{self.con.frames:05d}_{tag}.png"))

    def note(self, text):
        self.log.write(f"f{self.con.frames} {text}\n")
        self.log.flush()

    def poll(self):
        resources = self.word(RESOURCES_SLOT)
        for tag, pointer, offset, size in self.fields:
            base = resources
            if in_ram(resources) and pointer is not None:
                base = self.word(resources + pointer)
            now = bytes(self.con.read(base + offset, size)).hex() if in_ram(resources) and in_ram(base) else "-"
            if now != self.last.get(tag):
                self.note(f"{tag} {self.last.get(tag)} -> {now}")
                self.last[tag] = now
                if tag in self.shots:
                    self.shot(f"{tag}_{now}")

    def run(self, frames):
        result = None
        for _ in range(frames):
            result = self.plain(1)
            self.poll()
        return result

    def press(self, key, wait, tag):
        self.note(f"press {key}")
        self.F.hold(0, [key], 3)
        self.F.run(wait)
        self.shot(tag)

    def tap(self, x, y, wait, tag):
        self.note(f"touch {x},{y}")
        self.con.touch(x, y)
        self.F.run(4)
        self.con.touch()
        self.F.run(wait)
        self.shot(tag)

    def close(self):
        self.F.run = self.plain
        self.log.close()
