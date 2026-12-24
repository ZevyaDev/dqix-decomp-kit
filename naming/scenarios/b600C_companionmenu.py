import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600C_follower", os.path.join(os.path.dirname(__file__), "b600C_follower.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
L = C.L

START = {"save": "saves/story/013 - Wight Knight Defeated.sav"}
SLOT3 = L.fixed(L.GAME_STATE + 8 + 3 * 4)
IVOR = 2


def member(con):
    return L.u32(con, L.GAME_STATE + 8 + 3 * 4)


def member_data(con):
    obj = member(con)
    return L.u32(con, obj + 0x150) if L.in_ram(obj) else 0


FIELDS = [f for f in C.FIELDS if f[0] in ("isFinished", "isQueued", "loadTask", "step", "kind", "partyKind", "follower")]
FIELDS += [("slot3", SLOT3, 0, 4), ("slot3Kind", member_data, 0x56B, 1)]


def press(F, watch, key, wait, tag):
    F.hold(0, [key], 3)
    F.run(wait)
    watch.shot(tag)


def play(F):
    import dqix_flows
    con = F.cons[0]
    watch = L.Watch(F, "companionmenu", FIELDS)
    try:
        dqix_flows.boot_all(F)
        F.run(300)
        press(F, watch, "X", 90, "menu_before")
        press(F, watch, "B", 90, "church")
        con.write(C.PARTY_KIND, bytes([IVOR]))
        dqix_flows.leave_church(F, 0)
        F.run(300)
        watch.shot("outside")
        press(F, watch, "X", 90, "menu_after")
        press(F, watch, "A", 120, "items")
        press(F, watch, "A", 120, "holders")
        press(F, watch, "B", 60, "items_back")
        press(F, watch, "B", 60, "menu_back")
        press(F, watch, "Down", 20, "second_row")
        press(F, watch, "A", 150, "second_row_open")
    finally:
        watch.close()
