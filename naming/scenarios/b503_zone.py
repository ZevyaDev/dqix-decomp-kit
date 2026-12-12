import dqix_flows

START = {"save": "saves/dq9ds_kheg_aug30.sav"}


def play(F):
    dqix_flows.boot_all(F)
    F.run(300)
