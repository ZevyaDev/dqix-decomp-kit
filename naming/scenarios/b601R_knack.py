import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b474_talk", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b474_talk.py"))
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

START = T.START
TASK_POINTER = 0x022A6C28 + 0x3B50
JACKS_KNACK = 0xD7
SPELL_LIST_WINDOW = 17


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


class Log:
    def __init__(self, F):
        self.con = F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "R", "knack"))
        os.makedirs(self.out, exist_ok=True)
        self.fh = open(os.path.join(self.out, "run.log"), "w", encoding="utf-8", newline="\n")
        self.last = None
        self.step = F.run
        F.run = self.run

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def u16(self, addr):
        return struct.unpack("<H", bytes(self.con.read(addr, 2)))[0]

    def note(self, text):
        self.fh.write(f"f{self.con.frames} {text}\n")
        self.fh.flush()

    def shot(self, tag):
        from PIL import Image
        name = f"f{self.con.frames:05d}_{tag}.png"
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(self.out, name))
        self.note(f"shot {name} [{self.values()}]")

    def abbey(self):
        p = self.u32(T.ABBEY_SLOT)
        return p if ram(p) else 0

    def state(self):
        o = self.abbey()
        return tuple(bytes(self.con.read(o + 0x1F8, 2))) if o else None

    def values(self):
        node = self.u32(TASK_POINTER)
        task = "task -"
        if ram(node):
            raw = bytes(self.con.read(node, 0x24))
            task = (f"task {node:#x} type {raw[0]:#x} finished {raw[1]} queued {raw[2]} "
                    f"+1c {raw[0x1C]} +1e {raw[0x1E]} +1f {raw[0x1F]}")
        o = self.abbey()
        if not o:
            return f"{task} abbey -"
        message = struct.unpack("<h", bytes(self.con.read(o + 0x1EC, 2)))[0]
        return f"{task} abbey {o:#x} state {self.state()} message {message} menuFlags_1fc_ {self.con.read(o + 0x1FC, 1)[0]:#x}"

    def run(self, frames):
        result = None
        for _ in range(frames):
            result = self.step(1)
            now = self.values()
            if now != self.last:
                self.last = now
                self.note(now)
        return result

    def menu(self):
        for base in range(0x02388B00, 0x02389000, 4):
            if self.u32(base + 0x1BB8) == SPELL_LIST_WINDOW and ram(self.u32(base + 0x24A0)):
                if 0 < self.con.read(base + 0x2520, 1)[0] <= 0x20:
                    return base
        return 0


def find_action(F, L, menu):
    for page in range(6):
        for row in range(8):
            action = L.u16(menu + 0x1C26)
            L.note(f"page {page} row {row} action {action:#x}")
            if action == JACKS_KNACK:
                return True
            T.tap(F, L, "Down", 25)
        T.tap(F, L, "Right", 40)
    return False


def play(F):
    L = Log(F)
    T.to_abbot(F, L)
    T.until_state(F, L, (1, 1))
    F.run(20)
    L.shot("abbot_menu")
    T.until_gone(F, L, key="B")
    F.run(60)
    L.shot("abbot_closed")

    for key, wait in (("X", 60), ("Right", 20), ("A", 90), ("A", 120)):
        T.tap(F, L, key, wait)
    L.shot("spell_list")
    menu = L.menu()
    L.note(f"menu {menu:#x}")
    if not menu or not find_action(F, L, menu):
        L.shot("no_knack")
        return
    L.shot("knack_cursor")
    T.tap(F, L, "A", 60)
    L.shot("knack_used")
    for n in range(12):
        F.run(45)
        L.shot(f"knack{n:02d}")
        T.tap(F, L, "A", 45)
        if n > 2 and L.state() is not None:
            F.run(60)
            L.shot(f"knack{n:02d}_after")
            if L.state()[0] == 3:
                break
    T.until_gone(F, L, key="B")
    F.run(120)
    L.shot("end")
