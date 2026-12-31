import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b617", "R", "organise"))
GAME_STATE = 0x020F33D8
PARTY = 0x020F5DDC
MENU = 0x02388BAC
WINDOW_MEMBERS = 0xB
WINDOW_MESSAGE = 0x26
WINDOW_YES_NO = 0x25
NAMES = ("Kheg", "Melanie", "Natalia", "Garrek")


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "organise.log"), "w", encoding="utf-8", newline="\n")

    def u32(addr):
        return struct.unpack("<I", con.read(addr, 4))[0]

    def window():
        return struct.unpack("<i", con.read(MENU + 0x1BB8, 4))[0]

    def item_words():
        count = struct.unpack("<H", con.read(MENU + 0x7EC, 2))[0]
        items = u32(MENU + 0x7EC + 0xC)
        raw = con.read(items, count * 0x20)
        return {struct.unpack_from("<h", raw, k * 0x20 + 0x18)[0]: struct.unpack_from("<I", raw, k * 0x20 + 8)[0]
                for k in range(count)}

    def bag():
        ids, counts, slots = struct.unpack("<IIh", con.read(PARTY, 10))
        return {i: c for i, c in zip(struct.unpack(f"<{slots}h", con.read(ids, 2 * slots)),
                                     struct.unpack(f"<{slots}b", con.read(counts, slots))) if i >= 0}

    def items(tag):
        words = item_words()
        inside = bag()
        for index, who in enumerate(NAMES):
            data = u32(u32(GAME_STATE + 8 + 4 * index) + 0x150)
            held = struct.unpack("<8h", con.read(data + 0x454, 16))
            shown = " ".join(f"{i:#x}:{words[i] >> 20 & 1 if i in words else '?'}:bag{inside.get(i, 0)}"
                             if i >= 0 else "-1" for i in held)
            log.write(f"f{con.frames} {tag} {index} {who} held id:bit20:bag count {shown}\n")
        log.flush()

    def state(tag):
        active, following, step = struct.unpack("<iii", con.read(MENU + 0x1BB8, 12))
        cursor = struct.unpack("<h", con.read(MENU + 0x1BF0, 2))[0]
        holder, target = struct.unpack("<bb", con.read(MENU + 0x1C20, 2))
        message = struct.unpack("<h", con.read(MENU + 0x1C28, 2))[0]
        listed = struct.unpack("<5i", con.read(MENU + 0x1C38, 20))
        rows = struct.unpack("<5i", con.read(MENU + 0x1C50, 20))
        log.write(f"f{con.frames} {tag}: +0x1bb8 {active:#x} +0x1bbc {following:#x} +0x1bc0 {step} +0x1bf0 {cursor} "
                  f"+0x1c20 {holder} +0x1c21 {target} +0x1c28 {message:#x} +0x1c38 {listed} +0x1c50 {rows}\n")
        log.flush()
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))

    def tap(key, wait, tag):
        F.hold(0, [key], 3)
        F.run(wait)
        state(tag)

    def until(key, wanted, tag, tries=8):
        for _ in range(tries):
            tap(key, 60, tag)
            if window() == wanted:
                return
        raise RuntimeError(f"b617R_organise: {tag}: window {window():#x}, wanted {wanted:#x}")

    def cursor_to(row):
        for _ in range(8):
            if struct.unpack("<h", con.read(MENU + 0x1BF0, 2))[0] == row:
                return
            tap("Down", 30, f"down_to_{row}")
        raise RuntimeError(f"b617R_organise: row {row} not reached")

    def organise(row, tag):
        cursor_to(row)
        items(f"before_{tag}")
        until("A", WINDOW_MESSAGE, f"{tag}_question")
        for _ in range(8):
            if window() == WINDOW_YES_NO:
                break
            F.run(60)
            state(f"{tag}_wait")
            if window() != WINDOW_YES_NO:
                tap("A", 60, f"{tag}_advance")
        F.run(30)
        state(f"{tag}_yes_no")
        until("A", WINDOW_MESSAGE, f"{tag}_yes")
        items(f"after_{tag}")
        F.run(120)
        state(f"{tag}_done")

    try:
        F.run(30)
        tap("X", 60, "menu")
        tap("A", 90, "items")
        tap("A", 120, "everyday")
        for n in range(8):
            tap("Down", 30, f"holder{n}")
            if struct.unpack("<b", con.read(MENU + 0x1C20, 1))[0] == -1:
                break
        until("A", WINDOW_MEMBERS, "whose")
        organise(1, "kheg")
        for n in range(8):
            if window() == WINDOW_MEMBERS:
                break
            tap("A", 60, f"after_message{n}")
            if window() == 4:
                until("A", WINDOW_MEMBERS, "whose_again")
        cursor_to(0)
        organise(0, "party")
        for n in range(3):
            tap("A", 60, f"end{n}")
    finally:
        log.close()
