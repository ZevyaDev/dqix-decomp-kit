import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
WARDROBE = 0x021707C0
ITEM_LIST = 0x021707C4
ACCOLADES = 0x021707C8
MENUS = {"wardrobe": 0x0238DC1C, "itemlist": 0x0238BE4C, "accolades": 0x0238B904}
FIRST_OBJECT = 0x118
GRID, TEXT, WINDOW = 7, 8, 6


def in_ram(address):
    return 0x02000000 <= address < 0x02400000


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b605", "I", "sortlists"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "sortlists.log"), "w", encoding="utf-8", newline="\n")

    def word(address):
        return struct.unpack("<I", con.read(address, 4))[0]

    def text_at(address):
        if not in_ram(address):
            return None
        return con.read(address, 96).split(b"\0")[0].decode("latin-1")

    def dump_objects(name):
        node = word(MENUS[name] + FIRST_OBJECT)
        for _ in range(200):
            if not in_ram(node):
                break
            raw = con.read(node, 0x110)
            kind, key = struct.unpack_from("<HH", raw, 4)
            if kind == GRID:
                rows, columns, row, column = struct.unpack_from("<HHHH", raw, 0x24)
                page, count = struct.unpack_from("<hh", raw, 0x5C)
                cells = struct.unpack(f"<{rows * columns}H", con.read(struct.unpack_from("<I", raw, 0x20)[0], rows * columns * 2))
                log.write(f"  grid {key:#x} rows {rows} columns {columns} row {row} column {column} page {page} pageCount {count} cells {[hex(c) for c in cells]}\n")
            elif kind == TEXT:
                log.write(f"  text {key:#x} flags {raw[0xC]:#04x} window {struct.unpack_from('<H', raw, 0x34)[0]:#x} +0x45 {raw[0x45]:#04x} {text_at(struct.unpack_from('<I', raw, 0x20)[0])!r}\n")
            elif kind == WINDOW:
                log.write(f"  window {key:#x} +0x104 {struct.unpack_from('<h', raw, 0x104)[0]} +0x106 {struct.unpack_from('<h', raw, 0x106)[0]}\n")
            node = struct.unpack_from("<I", raw, 0x18)[0]

    def dump(name, tag):
        log.write(f"f{con.frames} {name} {tag}\n")
        if name == "wardrobe" and in_ram(word(WARDROBE)):
            log.write(f"  sortOrder {con.read(word(WARDROBE) + 0x7C, 1)[0]}\n")
        if name == "itemlist" and in_ram(word(ITEM_LIST)):
            log.write(f"  sortOrder {con.read(word(ITEM_LIST) + 0x10, 1)[0]}\n")
        if name == "accolades":
            block = struct.unpack("<4I", con.read(ACCOLADES, 16))
            log.write(f"  globals {[hex(p) for p in block]}\n")
            if all(in_ram(p) for p in block):
                log.write(f"  ids {struct.unpack('<24h', con.read(block[2], 48))}\n")
                log.write(f"  scratch ids {struct.unpack('<24h', con.read(block[1], 48))}\n")
                table = con.read(block[3], 0x14)
                log.write(f"  table entries {struct.unpack_from('<HH', table, 4)} +8 {struct.unpack_from('<I', table, 8)[0]:#x} +0x10 {table[0x10]}\n")
                node = struct.unpack_from("<I", table, 8)[0]
                chain = []
                while in_ram(node) and len(chain) < 24:
                    chain.append(word(node) & 0x1FF)
                    node = word(node + 8)
                log.write(f"  chain ids {chain}\n")
        dump_objects(name)
        log.flush()
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}_{tag}.png"))

    def press(key, wait, name=None, tag=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if tag:
            dump(name, tag)

    F.run(30)
    press("X", 60)
    press("Right", 20)
    press("Down", 20)
    press("A", 200)
    press("Down", 30)
    for name in ("wardrobe", "itemlist"):
        press("A", 200, name, "open")
        press("A", 150, name, "all")
        press("Right", 60)
        press("Down", 60, name, "moved")
        press("Select", 150, name, "select1")
        press("Select", 150, name, "select2")
        press("B", 120)
        press("B", 120)
        press("Down", 30)
    press("Down", 30, "accolades", "records")
    press("A", 200, "accolades", "open")
    press("Right", 60)
    press("Down", 60, "accolades", "moved")
    press("Select", 150, "accolades", "select1")
    press("Select", 150, "accolades", "select2")
    press("Select", 150, "accolades", "select3")
    press("Right", 60)
    press("Right", 60, "accolades", "page_right")
    for _ in range(4):
        press("B", 60)
    log.close()
