import importlib.util
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b510_lib", os.path.join(HERE, "b510_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
B = L.B
START = L.START
GAME_STATE = 0x020F33D8
NAMES = {0: "Kheg", 1: "Melanie", 2: "Natalia", 3: "Garrek"}


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def tactics(F):
    out = []
    for i in range(4):
        data = u32(F, u32(F, GAME_STATE + 8 + 4 * i) + 0x150)
        out.append(f"{NAMES[i]} {u32(F, data + 0x94C)}")
    return ", ".join(out)


class Run(L.Run):
    def log(self, F, tag):
        con = F.cons[0]
        os.makedirs(self.out, exist_ok=True)
        with open(os.path.join(self.out, "run.log"), "a") as fh:
            fh.write(f"f{con.frames} {tag} tactics {tactics(F)}\n")
        self.shot(F, tag)


def set_tactics(run, F, picks):
    L.begin(F)
    run.log(F, "menu0")
    run.keys(F, ["Down", "Down", "Down", "A", "A"])
    for member, moves in picks:
        for _ in range(member):
            run.keys(F, ["Down"])
        run.keys(F, ["A"] + moves + ["A"])
        for _ in range(member):
            run.keys(F, ["Up"])
    run.keys(F, ["B", "B", "Up", "Up", "Up"])


def fight(run, F, rounds):
    for turn in range(rounds):
        B.wait(F, "end of round", lambda: B.round_over(F), 3000)
        if B.finished(F):
            break
        B.attack_turn(F)
        run.log(F, f"round{turn}")
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
    F.run(60)
