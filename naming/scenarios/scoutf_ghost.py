import dqix_flows

START = {"save": "saves/story/003 - Angel Falls Night.sav"}


def play(F):
    def P(key, wait=60):
        F.hold(0, [key], 3)
        F.run(wait)

    def presses(count, wait=90, key="A"):
        for _ in range(count):
            P(key, wait)

    def walk(*points, steps=80):
        for x, z in points:
            F.move_to(0, x, z, max_steps=steps)

    dqix_flows.boot_all(F)
    presses(3, 150)
    presses(3, 100, "B")
    presses(5, 120, "B")
    F.hold(0, ["Down"], 160)
    F.run(200)
    for key, frames in (("Left", 30), ("Down", 60), ("Right", 30), ("Down", 150)):
        F.hold(0, [key], frames)
    F.run(200)
    F.move_to(0, tx=0.0, max_steps=20)
    F.hold(0, ["Down"], 100)
    F.run(300)
    walk((0, 8.5), (0, 1), (6, 0), (12, 0), (15.8, 0), (15.8, -4.5), steps=60)
    F.hold(0, ["Down"], 60)
    F.hold(0, ["Down", "Right"], 60)
    F.hold(0, ["Right"], 90)
    F.run(30)
    presses(51)
    F.run(100)
    walk((11, 9.3), (15.5, 9.3), (16, 2))
    F.run(30)
    walk((15.8, -3), (15.8, -5.6))
    F.hold(0, ["Up"], 6)
    F.run(20)
    P("A", 120)
    walk((20, 2), (21, -3), (19, -6), (15.8, -6))
    F.run(30)
    F.hold(0, ["Down", "Right"], 14)
    F.run(20)
    P("A", 120)
    F.hold(0, ["Down"], 10)
    F.hold(0, ["Right"], 6)
    F.run(20)
    P("A", 150)
    F.hold(0, ["Down"], 8)
    F.run(20)
    P("A", 150)
    F.hold(0, ["Down"], 3)
    F.hold(0, ["Left"], 3)
    F.run(20)
    P("A", 200)
    F.hold(0, ["Left"], 8)
    F.run(20)
    P("A", 200)
    presses(60)
    print("ghost end", F.pos(0), flush=True)
