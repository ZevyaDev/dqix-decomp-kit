import struct

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
SHOP_SLOT = 0x021D840C


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def press(F, key, wait=40):
    F.hold(0, [key], 3)
    F.run(wait)


def shop(con):
    return u32(con, SHOP_SLOT)


def state(con):
    obj = shop(con)
    if not 0x02000000 <= obj < 0x02400000:
        return None
    raw = bytes(con.read(obj + 0x1030, 0x20))
    return {"mode": struct.unpack_from("<i", raw, 0)[0], "message": struct.unpack_from("<h", raw, 6)[0],
            "state": raw[0xE], "step": raw[0xF], "count": raw[0xC], "item": struct.unpack_from("<H", raw, 0xA)[0],
            "flags": struct.unpack_from("<H", raw, 0x16)[0]}


def to_town(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    dqix_flows.leave_church(F, 0)
    F.run(30)


def to_item_shop_door(F):
    F.walk(0, ["Left"], lambda p: p[0] < 11.7)
    F.walk(0, ["Down"], lambda p: p[1] > 12.0)
    F.move_to(0, tx=7.5)
    F.move_to(0, tz=15.6)
    F.run(10)
    F.hold(0, ["Left"], 12)
    F.run(4)
    F.walk(0, ["Up"], lambda p: p[1] < 15.5)
    for z in (15.3, 14.8):
        F.move_to(0, tx=6.3, tol=0.3)
        F.walk(0, ["Up"] if F.pos(0)[1] > z else ["Down"], lambda p: abs(p[1] - z) < 0.3, max_steps=30)
        F.hold(0, ["Right"], 30)
        F.run(100)
        if F.pos(0)[0] > 7.6:
            break
        F.hold(0, ["Left"], 25)
    F.run(300)
    if not -5.6 < F.pos(0)[0] < -5.3:
        raise RuntimeError("b482_common: did not enter the item shop")


def talk_item_keeper(F):
    for _ in range(4):
        F.hold(0, ["Right"], 20)
        F.run(4)
    for _ in range(3):
        F.hold(0, ["Up"], 4)
        F.run(4)
    F.hold(0, ["A"], 3)
    F.run(60)
    F.hold(0, ["Right"], 3)
    F.run(4)
    F.hold(0, ["Up"], 3)
    F.hold(0, ["A"], 3)
    F.run(60)


def open_buy(F):
    for _ in range(12):
        s = state_of(F)
        if s and s["state"] == 2 and s["step"] == 2:
            return s
        press(F, "A", 100)
    raise RuntimeError("b482_common: buy list not open")


def item_shop_buy_list(F):
    to_town(F)
    to_item_shop_door(F)
    talk_item_keeper(F)
    open_buy(F)


def wait(F, step=None, state=None, message=None, limit=900):
    for _ in range(limit // 10):
        s = state_of(F)
        if s and (step is None or s["step"] == step) and (state is None or s["state"] == state) \
                and (message is None or s["message"] == message):
            return s
        F.run(10)
    raise RuntimeError(f"b482_common: wanted state {state} step {step} message {message}, have {state_of(F)}")


def state_of(F):
    return state(F.cons[0])


def keys(F, *names):
    for name in names:
        press(F, name, 25)


def dismiss(F, step=2):
    for _ in range(12):
        s = state_of(F)
        if s and s["step"] == step and s["message"] == -1:
            return s
        press(F, "A", 60)
    raise RuntimeError("b482_common: message did not close")


def open_quantity(F, downs=0):
    wait(F, step=2)
    keys(F, *["Down"] * downs)
    press(F, "A", 60)
    wait(F, step=4)


def confirm_quantity(F):
    press(F, "A", 60)
    wait(F, step=6)


def to_armour_shop(F):
    F.walk(0, ["Left"], lambda p: p[0] < 11.7)
    F.walk(0, ["Down"], lambda p: p[1] > 12.0)
    F.walk(0, ["Left"], lambda p: p[0] < 2.5, max_steps=30)
    F.walk(0, ["Up"], lambda p: p[1] < 6.2, max_steps=30)
    F.hold(0, ["Right"], 30)
    F.run(200)
    if not -5.1 < F.pos(0)[0] < -4.7:
        raise RuntimeError("b482_common: did not enter the armour shop")


def talk_armour_keeper(F):
    F.run(60)
    for _ in range(6):
        F.hold(0, ["Right"], 20)
        F.run(4)
    F.hold(0, ["A"], 3)
    F.run(50)


def armour_shop_buy_list(F):
    to_town(F)
    to_armour_shop(F)
    talk_armour_keeper(F)
    open_buy(F)


def to_village_shop(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    F.run(300)
    F.close(0)
    F.hold(0, ["Left"], 30)
    F.hold(0, ["Down"], 240)
    F.hold(0, ["Right"], 28)
    F.hold(0, ["Down"], 200)
    F.run(230)
    for _ in range(8):
        F.walk(0, ["Right"], lambda p: False, max_steps=4)
    for _ in range(6):
        F.hold(0, ["Down"], 8)
        F.run(2)
    F.hold(0, ["Right"], 40)
    F.run(150)
    if not -3.6 < F.pos(0)[0] < -3.0:
        raise RuntimeError(f"b482_common: did not enter the village shop {F.pos(0)}")
    F.run(60)
    for _ in range(2):
        F.hold(0, ["Right"], 20)
        F.run(4)
    F.hold(0, ["A"], 3)
    F.run(60)


def village_shop_buy_list(F):
    to_village_shop(F)
    open_buy(F)


def run_until_closed(F):
    for _ in range(10):
        if state_of(F) is None:
            return
        press(F, "B", 100)
    raise RuntimeError("b482_common: shop did not close")


def advance(F, step):
    for _ in range(14):
        s = state_of(F)
        if s and s["step"] == step and s["message"] == -1:
            return s
        press(F, "A", 80)
    raise RuntimeError(f"b482_common: step {step} not reached, have {state_of(F)}")
