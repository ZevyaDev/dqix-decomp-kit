import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b492_krak", os.path.join(os.path.dirname(__file__), "b492_krak.py"))
K = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K)

START = K.START
MENU = 0x021D83EC


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def status(con):
    m = u32(con, MENU)
    if not K.ptr(m):
        return "no menu"
    b = bytes(con.read(m, 0x398))
    i = lambda o: struct.unpack_from("<I", b, o)[0]
    s = lambda o: struct.unpack_from("<i", b, o)[0]
    h = lambda o: struct.unpack_from("<H", b, o)[0]
    line = (f"menu {m:#x} state {b[0x38F]} step {b[0x390]} task {s(0x354)} flags {h(0x394):#x} "
            f"+384 {struct.unpack_from('<b', b, 0x384)[0]} +385 {struct.unpack_from('<b', b, 0x385)[0]} +386 {b[0x386]} "
            f"+388 {b[0x388]} +389 {b[0x389]} +35c {struct.unpack_from('<h', b, 0x35C)[0]} "
            f"+8 {i(0x8):#x} +c {i(0xC):#x} +14 {i(0x14):#x} +18 {i(0x18):#x} +1c {i(0x1C):#x} +20 {i(0x20):#x} "
            f"+24 {i(0x24):#x} +28 {i(0x28):#x} +2c {i(0x2C):#x} +30 {i(0x30):#x} +38 {i(0x38):#x} +70 {b[0x70]:#x} "
            f"+e8 {i(0xE8):#x} +ec {i(0xEC):#x} +f8 {h(0xF8):#x} +fc {b[0xFC]} +14c {s(0x14C)}")
    tb = i(0x38)
    if K.ptr(tb):
        line += " tbl38 " + bytes(con.read(tb, 16)).hex()
    ml = i(0x14)
    if K.ptr(ml):
        mb = bytes(con.read(ml, 0x40))
        line += (f" ml +2c {struct.unpack_from('<I', mb, 0x2C)[0]:#x} +30 {struct.unpack_from('<I', mb, 0x30)[0]:#x} "
                 f"+38 {mb[0x38]} +39 {mb[0x39]} +3a {mb[0x3A]}")
    for name, off in (("bg", 0x1C), ("win", 0x20), ("spr", 0x24)):
        p = i(off)
        if K.ptr(p):
            if name == "bg":
                line += f" bg0 {bytes(con.read(p + 0x1C, 4)).hex()} bg1 {bytes(con.read(p + 0x3C, 4)).hex()}"
            elif name == "win":
                line += " winbg " + " ".join(f"{u32(con, p + n * 0xE0 + 4):#x}" for n in range(7))
                line += " winid " + " ".join(f"{con.read(p + n * 0xE0 + 0xC4, 1)[0]}" for n in range(7))
                line += " winb8 " + " ".join(f"{struct.unpack('<h', bytes(con.read(p + n * 0xE0 + 0xB8, 2)))[0]}" for n in range(7))
                line += " winba " + " ".join(f"{struct.unpack('<h', bytes(con.read(p + n * 0xE0 + 0xBA, 2)))[0]}" for n in range(7))
            else:
                line += " spr22 " + bytes(con.read(p + 0x12 * 0x28 + 0x22, 8 * 0x28 - 0x22 + 1)[::0x28]).hex()
    return line


def play(F):
    K.status = status
    K.OUTNAME = "krakmem"
    K.play(F)
