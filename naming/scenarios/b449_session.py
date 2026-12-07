import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b449", "session"))
GAME_STATE = 0x020F33D8
ZONE_ENTRY = GAME_STATE + 0x3F8
MUSIC_FLAGS = 0x02109BF4 + 0xC8
SCENE_DATA = 0x021D82E0
FRAME_COUNT = 0x02114E50
SLOTS = (0x36D0, 0x36FC, 0x3700, 0x3704, 0x3708, 0x370C, 0x371C, 0x3734, 0x3B4C, 0x3B60, 0x44C4)


def u8(con, addr):
    return con.read(addr, 1)[0]


def u16(con, addr):
    return struct.unpack("<H", con.read(addr, 2))[0]


def s32(con, addr):
    return struct.unpack("<i", con.read(addr, 4))[0]


def u32(con, addr):
    return struct.unpack("<I", con.read(addr, 4))[0]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


class Logged:
    def __init__(self, F, log):
        self.F, self.log, self.seen = F, log, {}
        self.cons = F.cons

    def shot(self, tag):
        from PIL import Image
        con = self.cons[0]
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames}_{tag}.png"))

    def state(self):
        con = self.cons[0]
        res = u32(con, GAME_STATE)
        out = {
            "game": f"mode {u8(con, GAME_STATE + 4)} titleState {s32(con, GAME_STATE + 0x7F6C)} "
                    f"movie {u8(con, GAME_STATE + 0x63D6)} +5ccc {u8(con, GAME_STATE + 0x5CCC) & 1} "
                    f"+63d8 {u16(con, GAME_STATE + 0x63D8)} +63da {u16(con, GAME_STATE + 0x63DA)}",
            "zoneEntry": f"+0 {u16(con, ZONE_ENTRY)} +7 {u8(con, ZONE_ENTRY + 7)} "
                         f"+10 {s32(con, ZONE_ENTRY + 0x10)} {s32(con, ZONE_ENTRY + 0x14)} {s32(con, ZONE_ENTRY + 0x18)} "
                         f"+1c {u16(con, ZONE_ENTRY + 0x1C)} +20 {s32(con, ZONE_ENTRY + 0x20)} "
                         f"+28 {s32(con, ZONE_ENTRY + 0x28)}",
            "music": f"+c8 {u8(con, MUSIC_FLAGS):#x}",
            "scene": f"021d82e0 +0 {u8(con, SCENE_DATA)} +4 {s32(con, SCENE_DATA + 4)}",
            "res": f"{res:#x}",
        }
        if ram(res):
            out["resources"] = (f"+0 {u32(con, res):#x} +28 {u8(con, res + 0x28)} +2b08 {s32(con, res + 0x2B08)} "
                                f"+4324 {s32(con, res + 0x4324)} "
                                f"+3634 {u8(con, res + 0x3634)} {u8(con, res + 0x3635)} "
                                f"+3646 {u8(con, res + 0x3646)} {u8(con, res + 0x3647)} "
                                f"+3658 {u8(con, res + 0x3658)} {u8(con, res + 0x3659)}")
            out["slots"] = " ".join(f"+{o:x} {u32(con, res + o):#x}" for o in SLOTS)
            menu = u32(con, res + 0x371C)
            if ram(menu):
                out["menuTask"] = f"+24 {u8(con, menu + 0x24)} +28 {s32(con, menu + 0x28)} +2c {s32(con, menu + 0x2C)}"
        obj = u32(con, GAME_STATE + 8)
        if ram(obj):
            data = u32(con, obj + 0x150)
            out["member0"] = f"obj {obj:#x} +18c {u32(con, obj + 0x18C):#x} data {data:#x}"
            if ram(data):
                out["member0"] += (f" +18 {u32(con, data + 0x18):#x} +496 {u16(con, data + 0x496):#x} "
                                   f"+49c {u8(con, data + 0x49C):#x}")
        return out

    def dump(self):
        con = self.cons[0]
        changed = []
        for key, value in self.state().items():
            if self.seen.get(key) != value:
                self.log.write(f"f{con.frames} {key}: {value} | frames {u32(con, FRAME_COUNT)}\n")
                self.seen[key] = value
                changed.append(key)
        if {"game", "res"} & set(changed):
            self.shot("_".join(sorted({"game", "res"} & set(changed))))
        self.log.flush()

    def run(self, frames):
        for _ in range(frames):
            self.F.run(1)
            self.dump()

    def hold(self, i, keys, frames):
        self.cons[i].set_keys(keys)
        self.run(frames)
        self.cons[i].set_keys([])


def tap(G, key, wait, name=None):
    G.hold(0, [key], 3)
    G.run(wait)
    if name:
        G.shot(name)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "session.log"), "w", encoding="utf-8") as log:
        G = Logged(F, log)
        G.dump()
        G.run(30)
        tap(G, "X", 60, "menu")
        tap(G, "Right", 20)
        tap(G, "Down", 20)
        tap(G, "Down", 20)
        tap(G, "A", 90, "misc")
        for _ in range(6):
            tap(G, "Down", 20)
        tap(G, "A", 120, "prompt")
        tap(G, "A", 120, "yes")
        for i in range(10):
            tap(G, "A", 60, f"after{i}")
        G.run(2400)
        G.shot("title")
        tap(G, "Start", 90, "start")
        for i in range(10):
            tap(G, "A", 200, f"resume{i}")
        G.run(600)
        G.shot("end")
        con = F.cons[0]
        con.touch(224, 16)
        G.run(10)
        G.shot("icon_touched")
        for step in range(1, 41):
            con.touch(224 - step * 3, 16 + step * 2)
            G.run(1)
        G.run(10)
        G.shot("icon_dragged")
        con.touch()
        G.run(60)
        G.shot("icon_released")
