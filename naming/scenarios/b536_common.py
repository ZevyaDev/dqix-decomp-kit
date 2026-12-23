def run_keys(F, keys, hold=6, wait=90):
    F.run(30)
    for key in keys.split():
        if key == "Wait":
            F.run(150)
            continue
        F.hold(0, [key], hold)
        F.run(wait)
