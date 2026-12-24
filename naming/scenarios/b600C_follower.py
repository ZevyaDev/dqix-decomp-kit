import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600C_lib", os.path.join(os.path.dirname(__file__), "b600C_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
PARTY_KIND = L.GAME_STATE + 0x2A04 + 0xF7D
TASK = L.resource(0x3BA0)
EVENT = L.resource(0x3734)
FOLLOWER = L.fixed(L.GAME_STATE + 8 + 0xCE * 4)


def follower(con):
    return L.u32(con, L.GAME_STATE + 8 + 0xCE * 4)


def follower_data(con):
    obj = follower(con)
    return L.u32(con, obj + 0x150) if L.in_ram(obj) else 0


def follower_record(con):
    obj = follower(con)
    return L.u32(con, obj + 0x1C4) if L.in_ram(obj) else 0


FIELDS = [("isFinished", TASK, 1, 1), ("isQueued", TASK, 2, 1), ("loadTask", TASK, 8, 2), ("step", TASK, 0xA, 1),
          ("kind", TASK, 0xB, 1), ("partyKind", L.fixed(PARTY_KIND), 0, 1), ("follower", FOLLOWER, 0, 4),
          ("memberKind", follower_data, 0x56B, 1), ("record", follower_record, 0, 0x24),
          ("spawnFacing", L.fixed(L.GAME_STATE), 0x7F5C, 4), ("spawnPosition", L.fixed(L.GAME_STATE), 0x7F60, 12),
          ("facing", follower, 0x50, 12), ("position", follower, 0x44, 12),
          ("event", EVENT, 0, 12), ("isZoneEntryEvent", EVENT, 0x9C, 1), ("isChainedEvent", EVENT, 0xFD, 1)]


def play(F):
    import dqix_flows
    con = F.cons[0]
    watch = L.Watch(F, "follower", FIELDS)
    try:
        dqix_flows.boot_all(F)
        F.run(120)
        watch.shot("booted")
        con.write(PARTY_KIND, bytes([4]))
        dqix_flows.leave_church(F, 0)
        F.run(200)
        watch.shot("outside")
        F.hold(0, ["Down"], 40)
        F.run(30)
        watch.shot("walked")
        con.write(PARTY_KIND, bytes([5]))
        dqix_flows.church_to_inn(F, 0)
        F.run(200)
        watch.shot("inn")
    finally:
        watch.close()
