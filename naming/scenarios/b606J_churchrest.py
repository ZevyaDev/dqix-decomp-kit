import importlib.util
import os
import struct

import kitpaths

spec = importlib.util.spec_from_file_location(
    "b606J_church", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b606J_church.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
C.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b606", "J", "churchrest"))

START = C.START
MESSAGE_STATE = 0x021152F4 + 0x9A0


def message_state(F):
    return struct.unpack("<i", F.cons[0].read(MESSAGE_STATE, 4))[0]


def play(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    C.watch(F, 1)
    for i in range(3):
        C.press(F, "A", 90, f"talk{i}")
    C.watch(F, 90)
    C.press(F, "A", 150, "confession")
    for i in range(16):
        if C.state(F) == (3, 4):
            break
        C.press(F, "A", 200, f"confess{i}")
    for i in range(12):
        C.write(f"f{F.cons[0].frames} state {C.state(F)} messageState {message_state(F)}")
        if C.state(F) != (3, 4):
            break
        if message_state(F) == 3:
            C.watch(F, 60)
            C.shot(F, "continue_question")
            C.press(F, "B", 10, "declined")
        else:
            C.press(F, "A", 60, f"read{i}")
    last = None
    for i in range(1200):
        C.watch(F, 1)
        now = (C.state(F), message_state(F))
        if now != last:
            last = now
            C.write(f"f{F.cons[0].frames} state {now[0]} messageState {now[1]}")
            C.shot(F, f"rest_{now[0][0]}_{now[0][1]}_{now[1]}")
        if C.state(F) == (9, 0) and message_state(F) not in (3, 0) and i % 60 == 59:
            C.press(F, "A", 20, f"page{i}")
    C.shot(F, "end")
