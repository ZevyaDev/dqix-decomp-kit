import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location(
    "b459_recruit", os.path.join(os.path.dirname(__file__), "b459_recruit.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

BLANK = os.path.join(kitpaths.SP, "names", "b459", "blank.sav")
MENU = 0x022A4590
GENDER_DOWNS = 0
TAG = "hero"

if not os.path.exists(BLANK):
    os.makedirs(os.path.dirname(BLANK), exist_ok=True)
    with open(BLANK, "wb") as f:
        f.write(b"\xff" * 0x80000)

START = {"save": BLANK}


def hub_fields(con):
    u8 = lambda a: con.read(a, 1)[0]
    s8 = lambda a: struct.unpack("<b", con.read(a, 1))[0]
    s16 = lambda a: struct.unpack("<h", con.read(a, 2))[0]
    u32 = lambda a: struct.unpack("<I", con.read(a, 4))[0]
    i32 = lambda a: struct.unpack("<i", con.read(a, 4))[0]
    return (f"step {s8(MENU + 0xC58)} sub {u8(MENU + 0xC59)} d96 {s16(MENU + 0xD96)} d98 {s16(MENU + 0xD98)} "
            f"d9c {u32(MENU + 0xD9C):#x} 804 {i32(MENU + 0x804):#x} da3 {u8(MENU + 0xDA3)} d95 {u8(MENU + 0xD95)} "
            f"c5c {i32(MENU + 0xC5C)} {i32(MENU + 0xC60)} {i32(MENU + 0xC64)}")


def dump_strings(con, log):
    u32 = lambda a: struct.unpack("<I", con.read(a, 4))[0]
    s16 = lambda a: struct.unpack("<h", con.read(a, 2))[0]

    def cstr(a):
        raw = con.read(a, 96)
        return raw.split(b"\0")[0].decode("latin-1")

    count = u32(MENU + 0xE0) & 0xFFF
    table = u32(MENU + 0xE4)
    found = {}
    for i in range(count):
        found[s16(table + 8 * i)] = u32(table + 8 * i + 4)
    for sid in (2001, 2002, 2101, 2102, 2200, 2500):
        log.write(f"string {sid}: {cstr(found[sid]) if sid in found else None}\n")
    log.write(f"strings {count} table {table:#x}\n")
    for name, addr in (("gp2", 0x0218ACD9), ("anim", 0x0218AD41)):
        log.write(f"{name} {addr:#x}: {cstr(addr)}\n")
    log.write("aa28 " + " ".join(f"{struct.unpack('<i', con.read(0x0218AA28 + 4 * k, 4))[0]:#x}" for k in range(6)) + "\n")
    log.write("aa98 " + " ".join(f"{u32(0x0218AA98 + 4 * k):#x}" for k in range(12)) + "\n")
    log.write("ptrs " + " ".join(f"+{o:x} {u32(MENU + o):#x}" for o in (0xB4, 0xB8, 0xE0, 0x7F8, 0x7FC, 0x878, 0x924, 0xC68, 0xCD8, 0xD88)) + f" menu {MENU:#x}\n")


def run(F, tag, gender_downs):
    import dqix_flows
    T = dqix_flows.T
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b520", tag))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, f"{tag}.log"), "w", encoding="utf-8", newline="\n")
    F.run(T["power_on_to_title"])
    F.hold(0, ["Start"], 4)
    F.run(T["title_start_to_log_list"] + 200)
    for n in range(4):
        F.hold(0, ["A"], 4)
        F.run(150)
    F.hold(0, ["A"], 4)
    last = None
    for _ in range(300):
        F.run(1)
        now = R.fields(con, MENU)
        if now != last:
            last = now
    keys = ["Down"] * gender_downs + ["A"] * 15 + ["Start", "A", "A"]
    dumped = False
    for n, key in enumerate(keys):
        F.hold(0, [key], 4)
        if n < len(keys) - 3:
            F.run(160)
        else:
            last = None
            for _ in range(160):
                F.run(1)
                now = hub_fields(con)
                if now != last:
                    log.write(f"f{con.frames} {now}\n")
                    if "step 10 " in now and (last is None or last.split()[3] != now.split()[3]):
                        R.shot(con, out, f"t_{now.split()[1]}_{now.split()[3]}")
                    last = now
        log.write(f"f{con.frames} after {key}: {hub_fields(con)}\n")
        if not dumped and n >= 2:
            dump_strings(con, log)
            dumped = True
    last = None
    step_shots = 0
    for i in range(1800):
        F.run(1)
        now = hub_fields(con)
        if now != last:
            log.write(f"f{con.frames} {now}\n")
            last = now
        if i % 30 == 0 and "step 10 " in now or "step 11 " in now and i % 30 == 0:
            R.shot(con, out, f"s_{now.split()[1]}_{now.split()[3]}")
            step_shots += 1
    R.shot(con, out, "end")
    log.write(f"f{con.frames} end: {hub_fields(con)}\n")
    log.close()


def play(F):
    run(F, TAG, GENDER_DOWNS)
