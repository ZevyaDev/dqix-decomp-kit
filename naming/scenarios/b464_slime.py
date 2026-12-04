import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
START = B.START
SCENE = 0x02391A50
GAME_STATE = 0x020F33D8
LIGHTING = 0x02107930
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b464", "slime"))
LAST = {}


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def shot(F, name):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))


def snapshot(con):
    s = {}
    s["dispcnt"] = f"{u32(con, 0x04000000):#010x} sub {u32(con, 0x04001000):#010x}"
    s["scene"] = (f"+0 {u32(con, SCENE):#x} +29c {u32(con, SCENE + 0x29C):#x} +2a0 {u32(con, SCENE + 0x2A0):#x} "
                  f"+2a4 {u32(con, SCENE + 0x2A4):#x} +e20 {u32(con, SCENE + 0xE20):#x} "
                  f"+e24 {con.read(SCENE + 0xE24, 1)[0]} +77f0 {u32(con, SCENE + 0x77F0):#x}")
    s["alloc"] = bytes(con.read(SCENE + 8, 0x14 * 5)).hex()
    s["cmds"] = bytes(con.read(SCENE + 0x5728, 0x30)).hex()
    pos = []
    for i in range(4):
        x, y, z, c, e = struct.unpack("<iiihh", bytes(con.read(SCENE + 0x5910 + 16 * i, 16)))
        pos.append(f"[{i}] ({x}, {y}, {z}) {c} {e}")
    s["pos5910"] = " ".join(pos)
    setup = u32(con, SCENE + 0x2A0)
    if 0x02000000 <= setup < 0x02400000:
        s["setup"] = bytes(con.read(setup, 0x40)).hex()
    gs = GAME_STATE
    s["gs"] = (f"+5728 {con.read(gs + 0x5728, 1)[0]} camera +3b0 {u32(con, gs + 0x3B0):#x} "
               f"protagonist {u32(con, gs + 0x3AC) & 0xFFFF}")
    zx, zy, zz, zr = struct.unpack("<iiih", bytes(con.read(gs + 0x3F8 + 0x10, 14)))
    s["zone_entry"] = (f"+0 {struct.unpack('<H', bytes(con.read(gs + 0x3F8, 2)))[0]:#x} "
                       f"+a {con.read(gs + 0x3F8 + 0xA, 1)[0]} +10 ({zx}, {zy}, {zz}) +1c {zr}")
    party = gs + 0x2A04
    s["party"] = f"+f78 {list(bytes(con.read(party + 0xF78, 4)))} +f7c {con.read(party + 0xF7C, 1)[0]}"
    timer, index = struct.unpack("<fi", bytes(con.read(LIGHTING + 0x94, 8)))
    s["lighting"] = f"+94 {timer:.4f} +98 {index}"
    objs = []
    for i in range(4):
        obj = u32(con, gs + 8 + 4 * i)
        if 0x02000000 <= obj < 0x02400000:
            f0 = u32(con, obj)
            p = struct.unpack("<iii", bytes(con.read(obj + 0x44, 12)))
            r = struct.unpack("<hhh", bytes(con.read(obj + 0x50, 6)))
            sv = struct.unpack("<iiiihhh", bytes(con.read(obj + 0x15C, 22)))
            objs.append(f"[{i}] {obj:#x} +0 {f0:#x} +44 {p} +50 {r} +15c {sv[0]} +160 {sv[1:4]} +16c {sv[4:7]}")
    s["members"] = " | ".join(objs)
    return s


def log(F, fh, tag=""):
    con = F.cons[0]
    snap = snapshot(con)
    for k, v in snap.items():
        if LAST.get(k) != v:
            fh.write(f"f{con.frames} {tag} {k}: {v}\n")
            LAST[k] = v


def play(F):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        log(F, fh, "start")
        shot(F, "start")
        for _ in range(120):
            if B.byte(F, B.BATTLE):
                break
            F.hold(0, ["Left"], 4)
            log(F, fh)
        for _ in range(240):
            F.run(1)
            log(F, fh)
        shot(F, "intro")
        B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
        log(F, fh, "menu")
        shot(F, "menu")
