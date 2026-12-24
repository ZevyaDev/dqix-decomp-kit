import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b601I_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601I_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

DEFEND = L.load("C8_battle_defend")
START = DEFEND.START
WALKING_EFFECTS = 0x02108F0C
ITEM_SPOT_MARKERS = 0x02109020
ITEM_SPOTS = L.GAME_STATE + 0x5CDC


def folder(name):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b602", "O", name))
    os.makedirs(out, exist_ok=True)
    return out


def sample(con):
    for index in range(4):
        obj = L.game_object(con, index)
        if not obj:
            continue
        status = L.u32(con, obj + 0x130)
        hp, mp = struct.unpack("<HH", bytes(con.read(status + 4, 4)))
        yield f"points {index}", (hp, mp), f"hp {hp} mp {mp}", None
        followed, line, leader, newest, target, started, flags = struct.unpack("<bBbbbBB", bytes(con.read(obj + 0x1C8, 7)))
        maximum = struct.unpack("<H", bytes(con.read(obj + 0xB4, 2)))[0]
        fall = struct.unpack("<h", bytes(con.read(obj + 0xAC, 2)))[0]
        motion = con.read(obj + 0xBE, 1)[0]
        trail = (followed, line, leader, newest, target, started, flags, maximum, fall, motion)
        yield f"trail {index}", trail, (f"followed {followed} line {line} leader {leader} +1cb {newest} +1cc {target} "
                                        f"+1cd {started} +1ce {flags:#x} +b4 {maximum:#x} +ac {fall} +be {motion}"), None
        record = L.u32(con, obj + 0x13C)
        if not L.in_ram(record):
            continue
        b = bytes(con.read(record, 0x4C))
        flags, count = struct.unpack_from("<I", b, 0x20)[0], b[0x34]
        progress, scale = struct.unpack_from("<ih", b, 0x38)
        path = (flags & 0x50, b[0x1C], b[0x1D], b[0x1F], count, progress, scale)
        x, _, z = struct.unpack("<iii", bytes(con.read(obj + 0x44, 12)))
        yield f"path {index}", path, (f"flags {flags:#x} +1c {b[0x1C]:#x} +1d {b[0x1D]:#x} +1f {b[0x1F]:#x} +34 {count} "
                                      f"cells {b[0x24:0x24 + min(count, 16)].hex()} +38 {progress} +3c {scale:#x} "
                                      f"+be {motion} x {x} z {z}"), None
    w = bytes(con.read(WALKING_EFFECTS + 0x94, 0x15))
    yield "walking", w, f"+94 {w[0:4].hex()} +98 {w[4:8].hex()} +9c {w[8]} +a8 {w[0x14]}", None
    m = bytes(con.read(ITEM_SPOT_MARKERS, 16))
    seconds = struct.unpack_from("<f", m, 4)[0]
    node = struct.unpack_from("<I", m, 12)[0]
    time = L.u32(con, node + 0x10) if L.in_ram(node) else 0
    spot = L.u32(con, ITEM_SPOTS + 4 * m[0])
    yield "spots", m[0], f"+0 {m[0]} +4 {seconds:.3f} +c {node:#x} its +10 {time:#x} record {spot:#010x}", None
    if L.in_ram(node):
        yield "marker", time // 0x4000, f"{node:#x} +10 {time:#x}", None


def play(F):
    L.folder = folder
    L.watch(F, DEFEND.play, sample, "walkstate")
