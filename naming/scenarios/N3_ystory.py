START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    F.run(60)
    F.hold(0, ["Y"], 3)
    F.run(240)
