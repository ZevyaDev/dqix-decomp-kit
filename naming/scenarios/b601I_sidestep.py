import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("b601I_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601I_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

DEFEND = L.load("C8_battle_defend")
START = DEFEND.START
INDICES = (0, 1, 2, 3, 0xC0)


def sample(con):
    for index in INDICES:
        obj = L.game_object(con, index)
        if not obj:
            continue
        offset, time = struct.unpack("<hH", bytes(con.read(obj + 0xBA, 4)))
        yield f"shake {index:#x}", (offset, time), f"offset {offset} time {time}", None
        draw_y = L.u32(con, obj + 0x124)
        yield f"drawY {index:#x}", draw_y, f"{draw_y:#x}", None
        record = L.u32(con, obj + 0x13C)
        if not L.in_ram(record):
            continue
        b = bytes(con.read(record, 0x58))
        flags = struct.unpack_from("<I", b, 0x20)[0]
        speed, pause = struct.unpack_from("<hH", b, 0x50)
        x, _, z = struct.unpack("<iii", bytes(con.read(obj + 0x44, 12)))
        name = L.animation_name(con, obj)
        value = (flags & 4, b[0x4C], b[0x4D], b[0x4E], b[0x4F], speed, b[0x54], b[0x56], name)
        text = (f"flag4 {int(bool(flags & 4))} +4c {b[0x4C]:#x} +4d {b[0x4D]:#x} +4e {b[0x4E]} +4f {b[0x4F]} "
                f"+50 {speed} +52 {pause} +54 {b[0x54]} +56 {b[0x56]} anim '{name}' x {x} z {z}")
        yield f"record {index:#x}", value, text, None
    segment = struct.unpack("<8i", bytes(con.read(L.SEGMENT, 32)))
    yield "segment", segment, " ".join(str(v) for v in segment), None


def play(F):
    L.watch(F, DEFEND.play, sample, "sidestep")
