import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/grotto.mst"}
RESOURCES_SLOT = 0x021D82E4
MESSAGE_WINDOW_SLOT = 0x0210781C
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
MAPS = GAME_STATE + 0x64F4
TASK_SLOT = 0x3B68
REGULAR, LEGACY = 1, 2


def in_ram(addr):
    return 0x02000000 <= addr < 0x02400000


class Run:
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "A", "mapreward"))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, "run.log"), "w", encoding="utf-8", newline="\n")
        self.last = None

    def word(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def note(self, text):
        self.log.write(f"f{self.con.frames} {text}\n")
        self.log.flush()

    def shot(self, tag):
        from PIL import Image
        name = f"f{self.con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), bytes(self.con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, name))
        self.note(f"shot {name}")

    def task(self):
        node = self.word(self.word(RESOURCES_SLOT) + TASK_SLOT)
        return node, bytes(self.con.read(node, 0x274)) if in_ram(node) else bytes(0x274)

    def values(self):
        node, raw = self.task()
        window = self.word(MESSAGE_WINDOW_SLOT)
        message = struct.unpack("<3i", bytes(self.con.read(window + 0x998, 12))) if in_ram(window) else None
        view = bytes(self.con.read(GAME_STATE + 0x646C, 0x18))
        return (f"task {node:#x} type {raw[0]:#x} finished {raw[1]} queued {raw[2]} step {raw[8]} map {raw[0xA:0x26].hex()} "
                f"name {raw[0x1EC:0x22C].split(bytes(1))[0]} text {raw[0x22C:0x26C].split(bytes(1))[0]} "
                f"+26c {raw[0x26C]} +26d {raw[0x26D]} +26e {raw[0x26E]} +270 {struct.unpack_from('<H', raw, 0x270)[0]} "
                f"requests {self.con.read(ZONE + 0x2744, 1)[0]} maps {self.con.read(MAPS, 1)[0]} "
                f"message {message} view {view.hex()}")

    def run(self, frames):
        for _ in range(frames):
            self.F.run(1)
            now = self.values()
            if now != self.last:
                self.last = now
                self.note(now)

    def press(self, key, wait, tag):
        self.note(f"press {key}")
        self.con.set_keys([key])
        self.run(3)
        self.con.set_keys([])
        self.run(wait)
        self.shot(tag)

    def request(self, tag, map_type, quality, seed):
        self.note(f"memory write: {tag} request type {map_type} quality/boss {quality} seed/level {seed}")
        self.con.write(ZONE + 0x2745, struct.pack("<BBxH", map_type, quality, seed)[:2])
        self.con.write(ZONE + 0x2748, struct.pack("<H", seed))
        self.con.write(ZONE + 0x2744, bytes([self.con.read(ZONE + 0x2744, 1)[0] | 1]))
        self.run(150)
        self.shot(tag)

    def fill(self):
        block = bytes(self.con.read(MAPS, 2 + 99 * 0x1C))
        first = block[2:2 + 0x1C]
        count = block[0]
        self.note(f"memory write: map count {count} -> 99, entries {count}..98 copy entry 0")
        self.con.write(MAPS + 2 + count * 0x1C, first * (99 - count))
        self.con.write(MAPS, bytes([99]))


def play(F):
    R = Run(F)
    try:
        R.run(60)
        R.shot("start")
        R.request("regular", REGULAR, 50, 0x1234)
        for n in range(5):
            R.press("A", 60, f"regular_a{n}")
        R.request("legacy", LEGACY, 1, 7)
        for n in range(5):
            R.press("A", 60, f"legacy_a{n}")
        R.fill()
        R.request("full_yes", REGULAR, 60, 0x2345)
        for n in range(6):
            R.press("A", 90, f"full_yes_a{n}")
        R.request("full_no", REGULAR, 70, 0x3456)
        for _ in range(8):
            if R.task()[1][8] == 3:
                break
            R.press("A", 90, "full_no_next")
        for n in range(6):
            R.press("B", 90, f"full_no_b{n}")
        R.run(200)
        R.shot("end")
    finally:
        R.log.close()
