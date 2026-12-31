import importlib.util
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b617Q_lib", os.path.join(HERE, "b617Q_lib.py"))
Q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)
B = Q.load("battle")
G = Q.load("GS2_mpbattle")
START = G.START
SURPRISE_SIDE = 0x8E49
TURN_COUNT = 0x8E20


def note(log, con, tag):
    battle = Q.u32(con, Q.SCENE_BATTLE)
    if 0x02000000 <= battle < 0x02400000:
        log.write(f"f{con.frames} {tag} battle {battle:#x} turn {struct.unpack('<i', con.read(battle + TURN_COUNT, 4))[0]} "
                  f"surpriseSide {Q.u8(con, battle + SURPRISE_SIDE)}")
    log.panels(con, tag)


def play(F):
    log = Q.Log("sessionambush")
    con = F.cons[0]
    with Q.Partner(F, "guest") as guest:
        F.run(30)
        for keys, frames in G.ROUTE:
            if keys:
                F.hold(0, keys, frames)
            else:
                F.run(frames)
        for _ in range(8):
            if B.byte(F, B.BATTLE) == 3:
                break
            F.hold(0, ["Left"], 24)
        for n in range(12):
            F.run(30)
            note(log, con, f"host_intro{n}")
            if Q.u8(con, Q.SCENE_STEP) in Q.COMMAND_INPUT_STEPS:
                break
        F.run(30)
        note(log, con, "host_step4")
        note(log, guest, "guest")
