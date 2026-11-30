import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M3", "choiceframe"))
CHOICE_LIST = 0x02115384


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "choiceframe.log"), "w", encoding="utf-8")
    con = F.cons[0]
    last = [None]

    def note():
        data = con.read(CHOICE_LIST, 0x240)
        state, width_scale, height_scale = struct.unpack("<i4xii", data[0xBC:0xCC])
        row = (data[0x232], data[0x233], data[0x234], state, width_scale, height_scale)
        if row != last[0]:
            log.write(f"f{con.frames} entries {row[0]} +0x233 {row[1]} +0x234 {row[2]} frame state {state} "
                      f"width scale {width_scale:#x} height scale {height_scale:#x}\n")
            log.flush()
            last[0] = row

    plain = F.run

    def run(frames):
        while frames > 0:
            plain(1)
            frames -= 1
            note()

    F.run = run
    F.run(30)
    F.go_npc(0, dqix_flows.NPC["Erinn"])
    F.run(90)
    dqix_flows.advance(F, 0, 1)
    dqix_flows.menu_pick(F, 0, 1)
    F.hold(0, ["Down"], 3)
    F.run(20)
    F.hold(0, ["A"], 3)
    F.run(500)
    F.hold(0, ["B"], 3)
    F.run(200)
    for _ in range(4):
        F.hold(0, ["A"], 3)
        F.run(60)
    F.close(0)
    F.run(60)
    log.close()
