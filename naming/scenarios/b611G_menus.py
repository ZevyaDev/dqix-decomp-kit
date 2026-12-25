import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b611", "G", "menus"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "menus.log"), "w", encoding="utf-8", newline="\n")

    def press(key, wait, tag=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if not tag:
            return
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{tag}.png"))
        log.write(f"f{con.frames} {tag}: state {con.read(0x021707E8, 0x20).hex()}"
                  f" first pages {con.read(0x02170820, 12).hex()}"
                  f" unlocked {con.read(0x02170838, 13).hex()}"
                  f" vocations {struct.unpack('<13i', con.read(0x02170854, 52))}\n")
        log.flush()

    F.run(30)
    press("X", 60)
    press("Right", 20)
    press("Down", 20)
    press("A", 200)
    press("Down", 30)
    press("A", 200, "wardrobe_all")
    press("Down", 40, "wardrobe_weapons")
    press("Down", 40, "wardrobe_armour")
    press("Down", 40, "wardrobe_accessories")
    press("B", 120)
    press("Down", 30)
    press("A", 200, "itemlist_all")
    press("Down", 40, "itemlist_items")
    press("Down", 40, "itemlist_important")
    press("B", 120)
    press("B", 60)
    press("B", 60)
    press("X", 60)
    press("Down", 20)
    press("Down", 20)
    press("A", 90)
    press("A", 150, "attributes")
    press("Right", 60, "attributes_right")
    press("Left", 60, "attributes_left")
    press("A", 120, "spells")
    press("Right", 60, "spells_right1")
    press("Right", 60, "spells_right2")
    press("Left", 60, "spells_left1")
    press("Left", 60, "spells_left2")
    press("Left", 60, "spells_left3")
    press("Y", 120, "spells_member1")
    press("Y", 120, "spells_member2")
    press("Y", 120, "spells_member3")
    press("A", 120, "abilities")
    press("Y", 120, "abilities_member0")
    log.close()
