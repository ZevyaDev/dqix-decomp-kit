import struct

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
ZONE = 0x020FB3F0
RECORD_SIZE = 0x368


def play(F):
    import dqix_flows
    con = F.cons[0]

    def records():
        count = con.read(ZONE + 0x476, 1)[0]
        base = struct.unpack("<I", con.read(ZONE + 0x478, 4))[0]
        out = []
        for i in range(count):
            rec = base + i * RECORD_SIZE
            uid, state = struct.unpack("<Hh", con.read(rec, 4))
            x, y, z = (v / 4096 for v in struct.unpack("<3i", con.read(rec + 0x24, 12)))
            out.append((uid, state, x, z))
        return out

    dqix_flows.boot_all(F)
    dqix_flows.leave_church(F, 0)
    tx, tz = records()[0][2:]
    F.walk(0, ["Right"], lambda p: p[0] > tx + 3.5)
    F.walk(0, ["Up"], lambda p: p[1] < tz)
    F.move_to(0, tx=tx + 1.0)
    F.move_to(0, tz=tz)
    for key in ("Left", "Up", "Down", "Left", "Right", "Down"):
        F.hold(0, [key], 2)
        F.run(10)
        F.hold(0, [key], 12)
