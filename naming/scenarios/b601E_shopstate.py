import importlib.util
import os
import struct

spec = importlib.util.spec_from_file_location("b601E_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601E_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
BASE = L.load("b482_armour")
START = BASE.START
SHOP = 0x02388B9C
WINDOW = 0x021152F4
READS = [("window +0x998", WINDOW + 0x998, 4), ("window +0x9a0", WINDOW + 0x9A0, 4), ("shop +0x1004", SHOP + 0x1004, 2),
         ("shop +0x1036", SHOP + 0x1036, 2), ("shop +0x1038", SHOP + 0x1038, 2), ("shop +0x103a", SHOP + 0x103A, 2),
         ("shop +0x103c", SHOP + 0x103C, 1), ("shop +0x103e", SHOP + 0x103E, 1), ("shop +0x1040", SHOP + 0x1040, 1),
         ("shop +0x1043", SHOP + 0x1043, 1)]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def genders(con, last):
    head = bytes(con.read(SHOP + 0x874, 0x18))
    count, items = struct.unpack_from("<H", head, 0)[0], struct.unpack_from("<I", head, 0xC)[0]
    if last.get("table") == (count, items) or not ram(items) or not 0 < count < 2000:
        return []
    last["table"] = (count, items)
    out = [f"item table count {count} items {items:#x}"]
    for i in range(count):
        item = bytes(con.read(items + i * 0x20, 0x20))
        data = struct.unpack_from("<I", item, 0)[0]
        if not ram(data) or struct.unpack_from("<I", item, 8)[0] & 0xF > 7:
            continue
        bits = struct.unpack("<I", bytes(con.read(data + 4, 4)))[0] >> 27 & 7
        out.append(f"{struct.unpack_from('<h', item, 0x18)[0]:#x}:{bits:03b}")
    return [" ".join(out)]


def play(F):
    L.play(F, BASE, "shopstate", READS, genders)
