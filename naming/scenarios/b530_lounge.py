import importlib.util
import os
import shutil
import struct
import tempfile

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("b466_npclog", os.path.join(HERE, "b466_npclog.py"))
N = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(N)

START = {"save": "states/guest.sav", "state": "states/inn.1.mst"}
PLAY = kitpaths.PLAY
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b530", "lounge"))
ZONE = 0x020FB3F0
RECEPTION = 0x02388BAC
WINDOW = 0x021152F4


class Log(N.NPCLog):
    def __init__(self, F, tag):
        self.F, self.con = F, F.cons[0]
        self.out = OUT
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, f"{tag}.log"), "w", encoding="utf-8")


def play(F):
    import dqix_flows
    from melonds_mcp.native import Console

    con = F.cons[0]
    L = Log(F, "npcs")
    work = tempfile.mkdtemp(prefix="b530_")
    host = Console(nickname="NamingHost")

    def zone():
        return struct.unpack("<H", bytes(con.read(ZONE, 2)))[0]

    def reception():
        state, step = struct.unpack("<hh", bytes(con.read(RECEPTION + 4, 4)))
        return state, step

    def wait(frames):
        F.run(frames)

    def press(keys, frames, cons=None):
        for c in cons or F.cons:
            c.set_keys(keys)
        wait(10)
        for c in cons or F.cons:
            c.set_keys([])
        wait(frames)

    try:
        save = os.path.join(work, "host.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "host.sav"), save)
        host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        host.load_state(os.path.join(PLAY, "states", "inn.0.mst"))
        F.cons.append(host)
        wait(30)
        for i in range(2):
            F.go_npc(i, dqix_flows.NPC["Erinn"])
        wait(90)
        for i in range(2):
            dqix_flows.advance(F, i, 1)
            dqix_flows.menu_pick(F, i, 1)
        press(["Down"], 20)
        for n in range(18):
            press(["A"], 140)
        for n in range(10):
            wait(300)
        press(["B"], 120)
        press(["A"], 300)
        for n in range(12):
            press(["A"], 140, [con])
            if reception() == (2, 2):
                break
        L.note(f"back at the counter: zone {zone()} pos {F.pos(0)} reception {reception()} guests {struct.unpack('<i', bytes(con.read(ZONE + 0x840 + 0x1B34, 4)))[0]}")
        L.dump("lobby")
        for _ in range(3):
            press(["B"], 90, [con])
        F.cons.remove(host)
        host.close()
        host = None
        L.note(f"after leaving the menu: zone {zone()} pos {F.pos(0)}")
        for target in (dict(tz=13.0), dict(tx=-4.5), dict(tz=8.0), dict(tx=-6.6), dict(tz=8.0)):
            F.move_to(0, **target)
        L.note(f"at the lounge door: zone {zone()} pos {F.pos(0)}")
        for _ in range(8):
            if zone() != 50101:
                break
            F.hold(0, ["Left"], 15)
            F.run(20)
        F.run(240)
        L.note(f"after the door: zone {zone()} pos {F.pos(0)}")
        L.dump("lounge")
        npc = L.u32(0x021075F4 + 0xC)
        sprite = L.u32(npc + 0x14)
        L.note("guest sprite position " + " ".join(str(L.s32(sprite + o) / 4096) for o in (4, 8, 0xC)))
        F.move_to(0, tx=-2.8, tz=5.0)
        L.note(f"beside the guest: pos {F.pos(0)}")
        F.hold(0, ["Up"], 10)
        F.run(60)
        L.shot("guest")
        F.move_to(0, tx=4.0, tz=9.0)
        for _ in range(8):
            if zone() != 50102:
                break
            F.hold(0, ["Right"], 15)
            F.run(20)
        F.run(240)
        L.note(f"back in the lobby: zone {zone()} pos {F.pos(0)}")
        for _ in range(8):
            if zone() != 50101:
                break
            F.hold(0, ["Left"], 15)
            F.run(20)
        F.run(240)
        L.note(f"in the lounge again: zone {zone()} pos {F.pos(0)}")
        L.dump("lounge2")
        L.shot("lounge2")
    finally:
        L.log.close()
        if host is not None:
            if host in F.cons:
                F.cons.remove(host)
            host.close()
        shutil.rmtree(work, ignore_errors=True)
