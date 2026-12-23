import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("battle", os.path.join(HERE, "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
RESOURCES = 0x022A6C28
PHASE_STATE = 0x021FFEFC
MESSAGE_WINDOW_SLOT = 0x0210781C
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b502", "exp"))
LAST = {}


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def i32(con, addr):
    return struct.unpack("<i", bytes(con.read(addr, 4)))[0]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def shot(F, name):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))


def snapshot(con):
    s = {}
    bm = u32(con, RESOURCES + 0x3718)
    scene = u32(con, bm + 0x6AC) if ram(bm) else 0
    if ram(scene):
        s["scene"] = (f"{scene:#x} step {i32(con, scene + 0xEAC)} exp {[i32(con, scene + 0x5758 + 4 * n) for n in range(4)]} "
                      f"gold {i32(con, scene + 0x5768)} +576c {con.read(scene + 0x576C, 1)[0]} "
                      f"+5588 {u32(con, scene + 0x5588):#x} +5900 {con.read(scene + 0x5900, 1)[0]} +6e24 {u32(con, scene + 0x6E24)}")
        panel = u32(con, scene + 0x5588)
        if ram(panel):
            s["panel"] = f"{panel:#x} +11a {con.read(panel + 0x11A, 1)[0]} +11b {con.read(panel + 0x11B, 1)[0]} +11c {con.read(panel + 0x11C, 1)[0]}"
    ph = u32(con, PHASE_STATE)
    if ram(ph):
        s["phase"] = (f"{ph:#x} +0 {i32(con, ph)} +4 {i32(con, ph + 4)} +11 {struct.unpack('<b', bytes(con.read(ph + 0x11, 1)))[0]} "
                      f"+12 {bytes(con.read(ph + 0x12, 4)).hex()} +18 {i32(con, ph + 0x18)}")
        rec = ph + 0x118
        count = con.read(ph + 0x2788, 1)[0]
        s["records"] = f"count {count} order {bytes(con.read(ph + 0x2789, 4)).hex()} n {con.read(ph + 0x278D, 1)[0]} " + " ".join(
            f"[{bytes(con.read(rec + 0x99C * n, 5)).hex()} {i32(con, rec + 0x99C * n + 4)} {bytes(con.read(rec + 0x99C * n + 8, 12)).split(bytes(1))[0].decode('latin1')}]"
            for n in range(min(count, 4)))
    s["gold"] = f"{u32(con, 0x020F6D48)}"
    members = []
    for n in range(4):
        record = 0x020F384C + n * 0x964
        vocation = u32(con, record + 0x950)
        level = struct.unpack("<H", bytes(con.read(record + 0x16C + 2 * vocation, 2)))[0]
        members.append(f"[{n} voc {vocation} lv {level} exp {u32(con, record + 0x138 + 4 * vocation)}]")
    s["members"] = " ".join(members)
    objs = []
    for n in list(range(4)) + list(range(0xC0, 0xC8)):
        ptr = u32(con, 0x020F33D8 + 8 + 4 * n)
        if ram(ptr) and struct.unpack("<H", bytes(con.read(ptr, 2)))[0] & 0x80:
            objs.append(f"[{n:#x} {ptr:#x} c1 {con.read(ptr + 0xC1, 1)[0]:#04x} c2 {con.read(ptr + 0xC2, 1)[0]:#04x}]")
    s["objs"] = " ".join(objs)
    mw = u32(con, MESSAGE_WINDOW_SLOT)
    if ram(mw):
        s["blink"] = f"+19af {con.read(mw + 0x19AF, 1)[0]} +19ca {con.read(mw + 0x19CA, 1)[0]}"
        s["mw"] = (f"{mw:#x} +998 {i32(con, mw + 0x998)} +9a0 {i32(con, mw + 0x9A0)} +19ae {con.read(mw + 0x19AE, 1)[0]} "
                   f"+19af {con.read(mw + 0x19AF, 1)[0]} +19b2 {con.read(mw + 0x19B2, 1)[0]} +19ca {con.read(mw + 0x19CA, 1)[0]}")
    return s


def log(F, fh):
    con = F.cons[0]
    changed = False
    for k, v in snapshot(con).items():
        if LAST.get(k) != v:
            fh.write(f"f{con.frames} {k}: {v}\n")
            LAST[k] = v
            changed = True
    return changed


def blink_shots(F, fh, state):
    con = F.cons[0]
    value = LAST.get("blink")
    if value is not None and value != state.get("last"):
        state["last"] = value
        state["due"] = con.frames + 8
    if state.get("due") is not None and con.frames >= state["due"]:
        state["due"] = None
        if state.get("n", 0) < 8:
            state["n"] = state.get("n", 0) + 1
            shot(F, "blink_" + state["last"].replace(" ", "_").replace("+", ""))


def play(F):
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        for _ in range(120):
            if B.byte(F, B.BATTLE):
                break
            F.hold(0, ["Left"], 4)
        start = snapshot(con)
        fh.write(f"f{con.frames} start gold: {start['gold']}\n")
        fh.write(f"f{con.frames} start members: {start['members']}\n")
        for _ in range(300):
            if B.round_over(F):
                break
            F.run(1)
        B.wait(F, "menu", lambda: B.round_over(F), 900)
        for _ in range(4):
            B.wait(F, "end of round", lambda: B.round_over(F), 3000)
            if B.finished(F):
                break
            B.attack_turn(F)
        shot(F, "won")
        last = None
        blinkstate = {}
        pending = 0
        for n in range(2400):
            if B.byte(F, B.BATTLE) == 0:
                break
            F.run(1)
            changed = log(F, fh)
            blink_shots(F, fh, blinkstate)
            if changed and "phase" in LAST and LAST["phase"] != last:
                last = LAST["phase"]
                pending = 6
            elif pending:
                pending -= 1
                if pending == 0:
                    shot(F, "phase")
            if n % 40 == 39 and B.byte(F, B.PHASE) == B.WON:
                B.press(F, "A")
        shot(F, "field")
        F.run(120)
        log(F, fh)
