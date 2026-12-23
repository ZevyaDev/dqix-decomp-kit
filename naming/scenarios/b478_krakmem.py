import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b478_krak", os.path.join(os.path.dirname(__file__), "b478_krak.py"))
K = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K)

START = K.START
BASE = K.status
WINDOW = 0x0210781C
MENU = 0x021D83EC
TALK = K.RESOURCES + 0x3710


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def status(con):
    parts = [BASE(con)]
    w = u32(con, WINDOW)
    if K.ptr(w):
        parts.append(f"window {w:#x} +1e28 {u32(con, w + 0x1E28):#x} +5c {u32(con, w + 0x5C):#x} "
                     f"+998 {u32(con, w + 0x998)}")
    parts.append(f"arena {K.RESOURCES + 0x87C:#x}")
    m = u32(con, MENU)
    if K.ptr(m):
        b = bytes(con.read(m + 0x394, 2))
        parts.append(f"menu {m:#x} +394 {struct.unpack('<H', b)[0]:#x} +434 {con.read(m + 0x434, 1)[0]}")
    t = u32(con, TALK)
    if K.ptr(t):
        tb = bytes(con.read(t, 0x13A))
        parts.append(f"talk {t:#x} +0 {tb[0]} +1 {tb[1]} +114 {struct.unpack_from('<I', tb, 0x114)[0]:#x} "
                     f"+11c {struct.unpack_from('<i', tb, 0x11C)[0]} +124 {struct.unpack_from('<i', tb, 0x124)[0]:#x} "
                     f"+139 {tb[0x139]}")
    return " | ".join(parts)


def play(F):
    K.status = status
    K.OUTNAME = "krakmem"
    K.play(F)
