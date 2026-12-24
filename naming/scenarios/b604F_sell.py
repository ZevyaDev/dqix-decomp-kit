import importlib.util
import os
import struct

import kitpaths

spec = importlib.util.spec_from_file_location("b482_common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b482_common.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
START = C.START
PARTY_GETTER = 0x02010828
CONFIRM = {5: (3, 5), 6: (5, 7), 8: (5, 7)}
FIELDS = {"state": ("B", 0x103E), "step": ("B", 0x103F), "message": ("<h", 0x1036), "itemId": ("<h", 0x103A), "quantity": ("B", 0x103C),
          "member": ("b", 0x1043), "members": ("<i", 0x1030), "+0x100c": ("<h", 0x100C), "+0x100e": ("<h", 0x100E),
          "+0x1010": ("<h", 0x1010), "+0x1012": ("<h", 0x1012), "page": ("<h", 0x1014), "pages": ("<h", 0x1016),
          "window": ("<h", 0xFFE), "markWindow": ("<h", 0xFFC), "flags": ("<H", 0x1046), "timer": ("B", 0x104A),
          "raised": ("B", 0x104B), "lowered": ("B", 0x104C)}


def fields(con):
    obj = C.shop(con)
    if not 0x02000000 <= obj < 0x02400000:
        return None
    raw = bytes(con.read(obj + 0xFF8, 0x58))
    out = {name: struct.unpack_from(fmt, raw, off - 0xFF8)[0] for name, (fmt, off) in FIELDS.items()}
    item = C.u32(con, obj + 8)
    out["item kind"] = out["item price"] = None
    if 0x02000000 <= item < 0x02400000:
        out["item kind"] = C.u32(con, item + 8) >> 12 & 3
        out["item price"] = struct.unpack("<H", bytes(con.read(item + 0x1A, 2)))[0]
    return out


def play(F):
    from PIL import Image
    con, plain, last = F.cons[0], F.run, {}
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "F", "sell"))
    os.makedirs(out)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n")

    def write(line):
        log.write(f"f{con.frames} {line}\n")
        log.flush()

    def run(frames):
        result = None
        while frames > 0:
            result = plain(min(frames, 2))
            frames -= 2
            now = fields(con)
            if now is None:
                continue
            lines = [f"{k} {last.get(k)} -> {v}" for k, v in now.items() if v != last.get(k)]
            last.update(now)
            if lines:
                write(" | ".join(lines))
        return result

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        write(f"shot {name}")

    def press(key, name, wait=40):
        F.hold(0, [key], 10)
        F.run(wait)
        shot(name)

    def settle(limit=40):
        for _ in range(limit):
            now = fields(con)
            if now and now["message"] == -1:
                F.run(16)
                return fields(con)
            F.hold(0, ["A"], 3)
            F.run(30)
        shot("lost")
        raise RuntimeError(f"b604F_sell: message did not close, have {fields(con)}")

    def reach(state, steps):
        for _ in range(12):
            now = settle()
            if now["state"] == state and now["step"] in steps:
                return now
            F.run(20)
        shot("lost")
        raise RuntimeError(f"b604F_sell: wanted {state} {steps}, have {fields(con)}")

    def choose(state, tag):
        for n in range(8):
            press("A", f"{tag}_pick{n}", 60)
            now = settle()
            if state != 5 and now["state"] == state and now["step"] in (2, 3):
                F.run(20)
                press("Up", f"{tag}_quantity_up")
                press("Down", f"{tag}_quantity_down")
                press("Up", f"{tag}_quantity_up_again")
                press("A", f"{tag}_quantity_chosen", 60)
                now = settle()
            if now["state"] == state and now["step"] in CONFIRM[state]:
                return
            reach(state, (1,))
            press("Down", f"{tag}_down{n}")
        raise RuntimeError(f"b604F_sell: nothing to sell in {tag}")

    def confirm(state, tag):
        for n in range(3):
            now = settle()
            if now["state"] != state or now["step"] not in CONFIRM[state]:
                return
            press("A", f"{tag}_yes{n}", 60)

    F.run = run
    try:
        C.to_town(F)
        C.to_item_shop_door(F)
        C.talk_item_keeper(F)
        reach(1, (1,))
        press("Down", "sell_entry")
        press("A", "sell_kinds", 60)
        reach(3, (1,))
        press("A", "items_chosen", 60)
        reach(4, (2,))
        shot("owners")
        press("A", "owner_chosen", 60)
        reach(5, (1,))
        shot("held_items")
        choose(5, "held")
        press("B", "held_refused", 60)
        reach(5, (1,))
        choose(5, "held_again")
        confirm(5, "held_again")
        reach(4, (2,))
        press("Up", "bag_entry")
        press("A", "bag_chosen", 60)
        reach(6, (1,))
        shot("bag_items")
        press("Right", "bag_next_page")
        press("Left", "bag_first_page")
        choose(6, "bag")
        confirm(6, "bag")
        reach(4, (2,))
        press("B", "owners_left", 60)
        reach(3, (1,))
        press("Down", "equipment_entry")
        press("A", "equipment_chosen", 60)
        reach(7, (2,))
        shot("equipment_kinds")
        for n in range(8):
            press("A", f"equipment_kind{n}", 60)
            if settle()["state"] == 8:
                break
            reach(7, (2,))
            press("Down", f"equipment_kind_down{n}")
        reach(8, (1,))
        shot("equipment_items")
        choose(8, "equipment")
        confirm(8, "equipment")
        F.run(200)
        shot("end")
    finally:
        F.run = plain
        log.close()
