import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b474_talk", os.path.join(os.path.dirname(__file__), "b474_talk.py"))
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

START = {"save": "saves/story/woodus_393hrs.sav"}
GAME_STATE = 0x020F33D8


class Logger(T.Logger):
    def __init__(self, F, case):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b517", case))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, f"{case}.log"), "w", encoding="utf-8")
        self.last = {}
        self.live = False
        self.later = []
        self.step = F.run
        F.run = self.run

    def dump(self):
        o = self.abbey()
        if not o:
            if self.live:
                self.live = False
                self.note("abbey object gone")
            return
        if not self.live:
            self.live = True
            self.note(f"abbey object {o:#x}")
        head = bytes(self.con.read(o, 0x30))
        tail = bytes(self.con.read(o + 0x1D0, 0x34))
        pv = self.u32(o + 4)
        preview = bytes(self.con.read(pv + 0x10, 0x50)) if 0x02000000 <= pv < 0x02400000 else b""
        window = self.window()
        block = (head, tail, preview, window)
        if block != self.last.get("block"):
            self.last["block"] = block
            self.note(f"+0 {head.hex()} +1d0 {tail.hex()} preview+10 {preview.hex()} window +998/+99c/+9a0 {window}")
            s, t = tail[0x28], tail[0x29]
            m0, m1 = struct.unpack("<hh", tail[0x1C:0x20])
            key = (s, t, m0, m1)
            if key != self.last.get("key"):
                self.last["key"] = key
                self.shot(f"s{s}_{t:x}_m{m0}_{m1}")
                self.later.append((self.con.frames + 40, f"s{s}_{t:x}_m{m0}_{m1}_later"))

    def members(self, tag):
        for i in range(4):
            obj = self.u32(GAME_STATE + 8 + 4 * i)
            if not 0x02000000 <= obj < 0x02400000:
                continue
            data = self.u32(obj + 0x150)
            if not 0x02000000 <= data < 0x02400000:
                continue
            v = self.u32(data + 0x950)
            equip = bytes(self.con.read(data + 0x4A4 + (v - 1) * 16, 16)).hex() if 1 <= v <= 12 else "-"
            self.note(f"{tag} member {i} object {obj:#x} data {data:#x} +950 {v} equipment +4a4[{v}] {equip} "
                      f"+16c {[self.u16(data + 0x16C + 2 * k) for k in range(13)]}")


def menu_to_grid(F, L, member_downs=0):
    T.until_state(F, L, (1, 1))
    F.run(20)
    L.shot("menu")
    T.tap(F, L, "A", 60)
    T.until_state(F, L, (2, 3))
    F.run(10)
    for _ in range(member_downs):
        T.tap(F, L, "Down", 20)
    L.shot("member_pick")
    T.tap(F, L, "A", 60)
    T.until_state(F, L, (3, 1))
    F.run(20)
    L.shot("grid")


def play(F):
    L = Logger(F, "change")
    T.to_abbot(F, L)
    L.members("before")
    menu_to_grid(F, L)
    for key in ("Right", "Down", "Down"):
        T.tap(F, L, key, 20)
    L.shot("vocation_pick")
    T.tap(F, L, "A", 60)
    T.until_state(F, L, (3, 3))
    F.run(20)
    L.shot("vocation_confirm")
    T.tap(F, L, "A", 60)
    T.until_gone(F, L)
    L.members("after")
    F.run(120)
    L.shot("end")
