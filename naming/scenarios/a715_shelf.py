"""Observatory shelf room: read the shelf at x -12.07; writes no game memory."""
import math
import struct

import dqix_flows

PLAYER_SLOT = 0x020F33D8 + 8
ZONE = 0x020FB3F0
QUEUE = 0x022A4314
START = {"save": "saves/story/001 - Observatory.sav"}


def word(F, a):
    return struct.unpack("<I", bytes(F.cons[0].read(a, 4)))[0]


def zone(F):
    return word(F, ZONE) & 0xFFFF


def step_to(F, wx, wz, tol=0.25):
    stuck = 0
    for _ in range(600):
        x, _, z = (v / 4096 for v in struct.unpack("<3i", bytes(F.cons[0].read(word(F, PLAYER_SLOT) + 0x44, 12))))
        dx, dz = wx - x, wz - z
        d = math.hypot(dx, dz)
        if d < tol or stuck > 20:
            return
        keys = []
        if abs(dx) > 0.38 * d:
            keys.append("Right" if dx > 0 else "Left")
        if abs(dz) > 0.38 * d:
            keys.append("Down" if dz > 0 else "Up")
        F.hold(0, keys, 2)
        nx, _, nz = (v / 4096 for v in struct.unpack("<3i", bytes(F.cons[0].read(word(F, PLAYER_SLOT) + 0x44, 12))))
        stuck = stuck + 1 if abs(nx - x) + abs(nz - z) < 0.01 else 0
        if stuck >= 8:
            return


def play(F):
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(8):
        F.hold(0, ["A"], 4)
        F.run(70)
    F.run(250)
    for _ in range(3):
        F.hold(0, ["Down"], 6)
        F.run(40)
    for _ in range(2):
        F.hold(0, ["A"], 4)
        F.run(120)
    for x, z in [(-2.75, -13.75), (-2.75, -13.5), (-2.75, -12.0)]:
        step_to(F, x, z)
    before = zone(F)
    for _ in range(12):
        if zone(F) != before:
            break
        F.hold(0, ["Up"], 6)
    F.run(150)
    for x, z in [(-6.75, 12.75), (-8.5, 15.5), (-9.25, 16.25), (-12.5, 16.25), (-12.5, 16.0), (-12.5, 14.0)]:
        step_to(F, x, z)
    F.run(150)
    for z in (11.5, 10.5, 9.5, 8.5, 8.0, 7.7):
        step_to(F, -12.07, z)
    F.hold(0, ["Up"], 4)
    F.run(10)
    F.hold(0, ["A"], 4)
    F.run(240)
    for _ in range(30):
        head = word(F, QUEUE)
        if head == 0 or bytes(F.cons[0].read(head, 1))[0] != 30:
            break
        F.hold(0, ["A"], 4)
        F.run(80)
    F.run(60)
