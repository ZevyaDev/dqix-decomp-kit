import importlib.util
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b617Q_lib", os.path.join(HERE, "b617Q_lib.py"))
Q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)
E = Q.load("b600E_latejoin")
A = E.A
START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}
MONSTER_ID = 0x81FE
UNWINNABLE_MONSTER = 0x320


class Session:
    def __init__(self, F, log):
        self.F, self.log = F, log
        self.cons = [F.cons[0]]

    def scene(self):
        con = self.cons[0]
        found = A.u32(con, A.u32(con, A.u32(con, A.RESOURCES) + 0x3718) + 0x6AC)
        return found if A.ram(found) else 0

    def battle(self, scene):
        found = A.u32(self.cons[0], scene + 0x29C)
        return found if A.ram(found) else 0

    def note(self, tag):
        con, scene = self.cons[0], self.scene()
        line = [f"f{con.frames} {tag} scene {scene:#x}"]
        if scene:
            ui = scene + 0x3760
            battle = self.battle(scene)
            monster = struct.unpack("<H", con.read(battle + MONSTER_ID, 2))[0] if battle else 0
            line[0] += (f" state {A.u8(con, scene + 0xEA8)} step {A.u8(con, scene + 0xEAC)} monsterId {monster:#x} "
                        f"selected {struct.unpack('<i', con.read(ui + 0x17C, 4))[0]} order {list(con.read(ui + 0x6C, 4))}")
            for i in range(4):
                raw = bytes(con.read(ui + 0x958 + i * Q.PANEL_SIZE, Q.PANEL_SIZE))
                line.append(f"  panel{i} member {struct.unpack_from('<i', raw, 0x4C)[0]} stack {list(raw[0x10:0x11 + raw[0x18]])} "
                            f"flags {raw[0x24]:#x} +0x87 {raw[0x87]} +0x445 {raw[Q.SHOWN]}")
        self.log.write("\n".join(line))
        self.log.shot(con, tag)


def join(F, s, host):
    F.run(30)
    hx, hz = host.pos()
    for keys, frames in E.HOST_ROUTE:
        host.hold(keys, frames) if keys else F.run(frames)
    for _ in range(12):
        if s.cons[1].read(E.BATTLE, 1)[0] == 3:
            break
        host.hold(["Left"], 24)
    bx, bz = host.pos()
    F.run(300)
    F.move_to(0, hx, hz)
    F.move_to(0, 3.51, 16.02)
    F.move_to(0, 0.2, 16.02)
    for reached in (lambda x, z: z > 25, None, lambda x, z: x < -30):
        if reached is None:
            F.move_to(0, -7.72, 31.73)
            F.move_to(0, 0.4, 32.12)
            continue
        for _ in range(60):
            if reached(*F.pos(0)):
                break
            F.hold(0, ["Down"], 6)
        F.run(150)
    F.move_to(0, -39.0, bz, max_steps=200)
    F.move_to(0, bx + 1.0, bz, max_steps=200)
    s.note("besidehost")
    for _ in range(16):
        if F.cons[0].read(E.BATTLE, 1)[0]:
            break
        x, z = F.pos(0)
        keys = (["Right" if x < bx else "Left"] if abs(x - bx) > 0.3 else [])
        keys += (["Down" if z < bz else "Up"] if abs(z - bz) > 0.3 else [])
        F.hold(0, keys or ["Left"], 6)
        F.hold(0, ["A"], 4)
        for _ in range(50):
            if s.scene():
                return
            F.run(1)


def play(F):
    log = Q.Log("guestpanels")
    con = F.cons[0]
    s = Session(F, log)
    host = A.Partner(s, "host.sav", "mp_joined.0.mst")
    real = None
    try:
        join(F, s, host)
        step = None
        for _ in range(3000):
            scene = s.scene()
            battle = s.battle(scene) if scene else 0
            if battle:
                now = (A.u8(con, scene + 0xEA8), A.u8(con, scene + 0xEAC))
                if now != step:
                    s.note(f"state{now[0]}_step{now[1]}")
                    step = now
                if now[0] == 7 and now[1] in Q.COMMAND_INPUT_STEPS:
                    break
                value = con.read(battle + MONSTER_ID, 2)
                if now[0] == 7 and struct.unpack("<H", value)[0] not in (0, UNWINNABLE_MONSTER):
                    real = value
                    con.write(battle + MONSTER_ID, struct.pack("<H", UNWINNABLE_MONSTER))
                    s.note("FORCED_monster_0x320")
            F.run(1)
        s.note("step4")
        if real is not None and battle:
            con.write(battle + MONSTER_ID, real)
        for n in range(4):
            F.run(30)
            s.note(f"after{n}")
    finally:
        host.close()
