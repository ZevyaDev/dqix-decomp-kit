import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = os.path.join(kitpaths.SP, "names", "b14", "O2", "setup")

MESSAGES = 0x02290C4C
OPTIONS = 0x02290C5C
METHOD = 0x02290CC8
AP_SEARCH = 0x02290CF8
USB_SEARCH = 0x02290D0C
SPRITE_SCREENS = 0x02290D28
OAM_IMAGES = 0x02290D60
ANY_ADDRESS = 0x02245FB0
NET_TEST = 0x0224E60C
NVRAM = 0x0224E6A0
LINK_STATE = 0x0224F620
THREAD = 0x0224B114
WORKER = 0x02291F24
HANDLER = 0x02250C18


def word(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def raw(con, addr, size):
    return bytes(con.read(addr, size))


def text(data):
    end = data.find(b"\0")
    return data[:end if end >= 0 else len(data)].decode("latin1")


def state(con):
    parts = [f"handler={word(con, HANDLER):08x}"]
    msg = word(con, MESSAGES)
    parts.append(f"msg={msg:08x}")
    if 0x02000000 <= msg < 0x02400000:
        parts.append("msgobj=" + ",".join(f"{w:08x}" for w in struct.unpack("<III", raw(con, msg, 12))))
    parts.append(f"sprites={word(con, SPRITE_SCREENS):08x} oam={word(con, OAM_IMAGES):08x}")
    opt = raw(con, OPTIONS, 12)
    parts.append(f"opt={opt[0]},{opt[1]},{struct.unpack_from('<I', opt, 4)[0]:08x},{struct.unpack_from('<I', opt, 8)[0]:08x}")
    met = raw(con, METHOD, 8)
    parts.append(f"method={met[0]},{struct.unpack_from('<b', met, 1)[0]},{met[2]},{struct.unpack_from('<I', met, 4)[0]:08x}")
    ap = word(con, AP_SEARCH)
    parts.append(f"apsearch={ap:08x}")
    if ap:
        parts.append(f"ap+1e5c={raw(con, ap + 0x1E5C, 1)[0]} ap0='{text(raw(con, ap + 0x1300, 0x20))}' ap0addr={raw(con, ap + 0x1320, 6).hex()}")
    usb = word(con, USB_SEARCH)
    parts.append(f"usbsearch={usb:08x}")
    if usb:
        parts.append(f"usb+1370={word(con, usb + 0x1370):08x} usb+1b94={raw(con, usb + 0x1B94, 3).hex()} usbpeer0={raw(con, usb + 0x1300, 7).hex()}")
    parts.append(f"anyaddr={raw(con, ANY_ADDRESS, 6).hex()}")
    test = struct.unpack("<IIIIII", raw(con, NET_TEST, 0x18))
    parts.append(f"nettest={test[0]:08x},{test[1]:x},{test[5]:08x}")
    nv = struct.unpack("<HHII", raw(con, NVRAM, 12))
    parts.append(f"nvram={nv[0]:x},{nv[1]:x},{nv[2]:x},{nv[3]:x}")
    link = struct.unpack("<10I", raw(con, LINK_STATE, 0x28))
    parts.append("link=" + ",".join(f"{w:x}" for w in link))
    th = struct.unpack("<5I", raw(con, THREAD, 0x14))
    parts.append("thread=" + ",".join(f"{w:x}" for w in th))
    wk = struct.unpack("<8I", raw(con, WORKER, 0x20))
    parts.append("worker=" + ",".join(f"{w:x}" for w in wk))
    return " ".join(parts)


def play(F):
    import dqix_flows
    from PIL import Image

    T = dqix_flows.T
    con = F.cons[0]
    out = kitpaths.fresh(OUT)
    os.makedirs(out)
    lines = []
    last = [None]

    def snap(label):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames}_{label}.png"))
        lines.append(f"{con.frames} shot {label}")

    def step(frames):
        for _ in range(frames):
            F.run(1)
            now = state(con)
            if now != last[0]:
                lines.append(f"{con.frames} {now}")
                last[0] = now

    def press(key, frames, label=None):
        lines.append(f"{con.frames} press {key}")
        F.hold(0, [key], 3)
        step(frames)
        if label:
            snap(label)

    def tap(x, y, frames, label=None):
        lines.append(f"{con.frames} tap {x},{y}")
        con.touch(x, y)
        F.run(6)
        con.touch()
        step(frames)
        if label:
            snap(label)

    try:
        F.run(T["power_on_to_title"])
        F.hold(0, ["Start"], 4)
        F.run(T["title_start_to_log_list"])
        F.hold(0, ["A"], 4)
        F.run(T["title_start_to_log_list"])
        for _ in range(2):
            F.hold(0, ["Down"], 3)
            F.run(T["menu_cursor_step"])
        F.hold(0, ["A"], 3)
        step(900)
        snap("top")
        press("A", 300, "connections")
        tap(128, 63, 300, "conn2_method")
        press("Down", 60, "method_down")
        press("Up", 60, "method_up")
        press("A", 300, "search")
        step(300)
        snap("aplist")
        press("A", 600, "pick_ap")
        press("B", 300, "saved_b")
        press("A", 300, "saved_ok")
        step(900)
        snap("tested")
        press("A", 300, "after_test")
        tap(128, 138, 300, "usb")
        press("A", 600, "usb_search")
        press("A", 300, "usb_ok")
        press("B", 300, "usb_back")
        press("B", 300, "top_again")
        tap(215, 95, 300, "options")
        press("Down", 60, "options_down")
        press("A", 120, "erase_refused")
        press("Down", 60, "options_down2")
        press("A", 120, "transfer_refused")
        press("Up", 60, "options_up")
        press("Up", 60, "options_up2")
        press("A", 300, "system_info")
        press("B", 300, "info_back")
        press("B", 300, "options_back")
    finally:
        with open(os.path.join(out, "setup.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
