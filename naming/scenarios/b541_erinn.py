START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    import dqix_flows
    F.run(30)
    for _ in range(2):
        F.go_npc(0, dqix_flows.NPC["Erinn"])
        F.run(90)
        for _ in range(2):
            dqix_flows.advance(F, 0, 1, 90)
        F.run(120)
        F.cons[0].set_keys(["B"])
        F.run(3)
        F.cons[0].set_keys([])
        F.run(150)
        F.cons[0].set_keys(["A"])
        F.run(3)
        F.cons[0].set_keys([])
        F.run(150)
