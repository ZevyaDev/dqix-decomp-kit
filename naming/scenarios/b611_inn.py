START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def press(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    from dqix_flows import NPC
    F.run(30)
    for _ in range(2):
        F.go_npc(0, NPC["Erinn"])
        F.run(90)
        for _ in range(8):
            press(F, "A", 90)
    for _ in range(6):
        press(F, "B", 90)
