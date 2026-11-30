import os
import struct
import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = os.path.join(kitpaths.SP, "names", "b13", "O1", "wfc")
CONNECTION = 0x0224E53C
BUFFERS = 0x0224E5C4
ERROR = 0x0224E5A4
LOGIN_STEP = 0x0224E5B4
SCAN = 0x0224E5DC
USB = 0x0224E580
USB_LINK = 0x0224E590
STACK_ALLOCATE = 0x0224C994
MAC = 0x0224CE68
SEARCH_PAGE = 0x02290C80
BG_UPLOAD = 0x02290CE8
HTTP_MEMORY = 0x02290FBC
HEAP = 0x02291E3C
HANDLER = 0x02250C18


def word(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def raw(con, addr, size):
    return bytes(con.read(addr, size))


def state(con):
    parts = [f"handler={word(con, HANDLER):08x}"]
    link = word(con, CONNECTION)
    parts.append(f"link={link:08x}")
    if link:
        parts.append(f"link+2260={word(con, link + 0x2260)}")
    block = word(con, BUFFERS + 0xC)
    parts.append(f"buffers+c={block:08x}")
    if block:
        body = raw(con, block, 0x18)
        parts.append(f"block+9={body[9]} block+16={body[0x16]}")
    error = struct.unpack("<ii", raw(con, ERROR, 8))
    parts.append(f"error={error[0]},{error[1]}")
    login = struct.unpack("<iI", raw(con, LOGIN_STEP, 8))
    parts.append(f"e5b4={login[0]},{login[1]:08x}")
    scan = struct.unpack("<IIi", raw(con, SCAN, 12))
    parts.append(f"e5dc={scan[0]:08x},{scan[1]:08x},{scan[2]}")
    parts.append(f"e580={word(con, USB):08x} e590={word(con, USB_LINK):08x}")
    parts.append(f"c994={word(con, STACK_ALLOCATE):08x} ce68={raw(con, MAC, 6).hex()}")
    page = raw(con, SEARCH_PAGE, 8)
    parts.append(f"c80+0={page[0]} c80+2={struct.unpack_from('<H', page, 2)[0]} c80+4={struct.unpack_from('<I', page, 4)[0]:08x}")
    upload = struct.unpack("<III", raw(con, BG_UPLOAD, 12))
    parts.append(f"ce8={upload[0]:08x},{upload[1]:08x},{upload[2]:08x}")
    http = struct.unpack("<IIII", raw(con, HTTP_MEMORY, 16))
    parts.append(f"fbc={http[0]:x},{http[1]:x},{http[2]:08x},{http[3]:08x}")
    parts.append(f"heap={raw(con, HEAP, 0x10).hex()}")
    return " ".join(parts)


def run_name(base):
    os.makedirs(OUT, exist_ok=True)
    name, n = base, 1
    while True:
        try:
            with open(os.path.join(OUT, f"{name}.log"), "x", encoding="utf-8"):
                return name
        except FileExistsError:
            n += 1
            name = f"{base}.r{n}"


def snap(F, run, label):
    from PIL import Image
    con = F.cons[0]
    folder = os.path.join(OUT, f"{run}_shots")
    os.makedirs(folder, exist_ok=True)
    px = bytes(con.screen())
    image = Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB")
    image.save(os.path.join(folder, f"f{con.frames}_{label}.png"))


def step(F, out, frames):
    con = F.cons[0]
    for _ in range(frames):
        F.run(1)
        now = state(con)
        if now != step.last:
            out.append(f"{con.frames} {now}")
            step.last = now


step.last = None


def tap(F, out, x, y, label, frames):
    out.append(f"{F.cons[0].frames} tap ({x}, {y}) {label}")
    F.cons[0].touch(x, y)
    F.run(6)
    F.cons[0].touch()
    step(F, out, frames)


def press(F, out, key, label, frames):
    out.append(f"{F.cons[0].frames} press {key} ({label})")
    F.hold(0, [key], 3)
    step(F, out, frames)


def test_connection(F, out, run, label):
    tap(F, out, 190, 36, "Test Connection", 60)
    snap(F, run, f"{label}_start")
    for i in range(6):
        step(F, out, 180)
        snap(F, run, f"{label}{i}")
    press(F, out, "A", "test result", 300)
    snap(F, run, f"{label}_end")


def play(F):
    import dqix_flows
    T = dqix_flows.T
    run = run_name("wfc")
    out = []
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
        step(F, out, 900)
        snap(F, run, "top")
        tap(F, out, 90, 100, "Nintendo Wi-Fi Connection Settings button", 300)
        snap(F, run, "list")
        press(F, out, "A", "Connection 1", 300)
        snap(F, run, "settings")
        test_connection(F, out, run, "test")
        tap(F, out, 220, 67, "SSID Edit", 300)
        snap(F, run, "ssid_keyboard")
        tap(F, out, 40, 112, "key q", 30)
        snap(F, run, "ssid_typed")
        tap(F, out, 192, 179, "OK", 300)
        snap(F, run, "ssid_ok")
        test_connection(F, out, run, "badtest")
        tap(F, out, 180, 122, "Auto-obtain IP Address: No", 120)
        snap(F, run, "auto_ip_no")
        tap(F, out, 228, 152, "IP Address: Edit", 300)
        snap(F, run, "ip_keypad")
        tap(F, out, 100, 80, "keypad 7", 60)
        snap(F, run, "ip_digit")
        press(F, out, "B", "leave keypad", 300)
        snap(F, run, "ip_left")
        for i in range(6):
            press(F, out, "B", "back", 240)
            snap(F, run, f"back{i}")
    finally:
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, f"{run}.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(out) + "\n")
