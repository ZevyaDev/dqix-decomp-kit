import importlib.util
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b617Q_lib", os.path.join(HERE, "b617Q_lib.py"))
Q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)
B = Q.load("battle")
START = B.START
SURPRISE_SIDE = 0x8E49
TURN_COUNT = 0x8E20
PARTY_SURPRISED = 2


def play(F):
    log = Q.Log("ambush")
    con = F.cons[0]
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    step = None
    for _ in range(900):
        battle = Q.u32(con, Q.SCENE_BATTLE)
        if not 0x02000000 <= battle < 0x02400000:
            F.run(1)
            continue
        now = Q.u8(con, Q.SCENE_STEP)
        if now != step:
            log.write(f"f{con.frames} scene step {now} battle {battle:#x} turn {struct.unpack('<i', con.read(battle + TURN_COUNT, 4))[0]} "
                      f"surpriseSide {Q.u8(con, battle + SURPRISE_SIDE)}")
            step = now
        if now in Q.COMMAND_INPUT_STEPS:
            break
        con.write(battle + SURPRISE_SIDE, bytes([PARTY_SURPRISED]))
        F.run(1)
    log.panels(con, "FORCED_surprise_2")
    for n in range(6):
        F.run(30)
        log.panels(con, f"after{n}")
    for _ in range(1500):
        F.run(2)
        if Q.u8(con, Q.SCENE_STEP) in Q.COMMAND_INPUT_STEPS and B.hand(F) is not None:
            break
    F.run(30)
    log.panels(con, "round2_menu")
    for panel in (1, 3):
        con.write(Q.PANELS + panel * Q.PANEL_SIZE + Q.SHOWN, b"\0")
        F.run(30)
        log.panels(con, f"FORCED_panel{panel}_445_0")
    B.press(F, "A")
    F.run(40)
    log.panels(con, "fight_with_two_hidden")
    for i in range(5):
        B.press(F, "Down" if i < 2 else "A")
        F.run(40)
        log.panels(con, f"k{i}")
    for panel in (1, 3):
        con.write(Q.PANELS + panel * Q.PANEL_SIZE + Q.SHOWN, b"\1")
    F.run(30)
    log.panels(con, "FORCED_445_1")
