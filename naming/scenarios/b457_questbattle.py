import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
START = B.START
QUESTS = 0x02109418
SCRIPT = 0x02109D88
PHASE_STATE = 0x021FFEFC
SCENE = 0x02391A50
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b457", "questbattle"))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "a") as fh:
        fh.write(line + "\n")


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{name}.png"))


def quests(con):
    raw = bytes(con.read(QUESTS, 4 + 16 * 8))
    out = []
    for i in range(raw[0]):
        word, = struct.unpack_from("<I", raw, 4 + 16 * i)
        count, = struct.unpack_from("<H", raw, 4 + 16 * i + 0xA)
        out.append(f"[{i}] id {word & 0x1FF} bit14 {word >> 14 & 1} bit15 {word >> 15 & 1} bit16 {word >> 16 & 1} "
                   f"+a {count}")
    return f"accepted {raw[0]} " + " ".join(out)


def log(F, tag=""):
    con = F.cons[0]
    ptr, = struct.unpack("<I", bytes(con.read(PHASE_STATE, 4)))
    state = struct.unpack("<3i", bytes(con.read(ptr, 12))) if 0x02000000 <= ptr < 0x02400000 else None
    scene = bytes(con.read(SCENE + 0xEAC, 4)) + bytes(con.read(SCENE + 0x5588, 0x3C))
    phase, = struct.unpack_from("<i", scene, 0)
    panel, current, script, messages = struct.unpack_from("<IhxxII", scene, 4)
    count, shown, msgstate, flag = struct.unpack_from("<hhhB", scene, 4 + 0x30)
    line = (f"f{con.frames} {tag} battle {B.byte(F, B.BATTLE)} endphase {phase} phasestate {ptr:#x} "
            f"{list(state) if state else '-'} panel {panel:#x} script {script:#x} messages {messages:#x} "
            f"current {current} +55b8 {count} +55ba {shown} +55bc {msgstate} +55be {flag}")
    g, = struct.unpack("<I", bytes(con.read(SCRIPT, 4)))
    if 0x02000000 <= g < 0x02400000 and g == script:
        s = struct.unpack("<11i", bytes(con.read(g + 0x64, 0x2C)))
        line += f" | +64 {s[0]} +68 {s[1]} +6c {s[2]} +70 {list(s[3:7])} +84 {s[8]} +88 {s[9]} +8c {s[10]}"
    write(line + " | " + quests(con))


def defend_round(F):
    B.choose(F)
    for member in range(4):
        B.choose(F, ("Down", 2), last=member == 3)


def play(F):
    log(F, "start")
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    defend_round(F)
    for turn in range(3 + B.ATTACK_TURNS):
        B.wait(F, "end of round", lambda: B.round_over(F), 3000)
        if B.finished(F):
            break
        if turn < 2:
            defend_round(F)
        else:
            B.attack_turn(F)
    for k in range(60):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        for _ in range(30):
            log(F)
            F.run(1)
    B.wait(F, "field", lambda: B.byte(F, B.BATTLE) == 0, 600)
    log(F, "field")
    F.run(120)
    log(F, "done")
