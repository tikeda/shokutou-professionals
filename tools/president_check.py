"""社長（クリアで解放。ここでは解放済みにして選ぶ）の技を実際の入力で出して撮る。
review/13-president.gif に動き、review/13-president.png にコマを並べた画像を書く。"""
from PIL import Image
from play import Game, no_cpu, ROOT


def start():
    g = Game(ch=5)
    for _ in range(100):
        no_cpu(g); g.run(1)
    assert g.u8("round_state") == 1 and g.f(0, "ch") == 5
    return g


def step(g, n, *buttons, shot=False):
    for _ in range(n):
        no_cpu(g); g.hold(*buttons); g.run(1, shot=shot)


def close(g, gap):
    while (g.f(1, "x") - g.f(0, "x")) / 16 > gap:
        step(g, 1, "right")
    step(g, 6)


gif, rows = [], []
for name, gap, act in (("弱「ボーナス」", 20, lambda g: (step(g, 2, "a", shot=True), step(g, 24, shot=True), step(g, 2, "a", shot=True), step(g, 30, shot=True))),
                       ("強「買収」", 20, lambda g: (step(g, 2, "b", shot=True), step(g, 70, shot=True))),
                       ("必殺「上場」", 22, lambda g: (step(g, 3, "down", shot=True), step(g, 2, "down", "right", shot=True), step(g, 2, "right", shot=True),
                                                    step(g, 1, "right", "a", shot=True), step(g, 100, shot=True)))):
    g = start(); close(g, gap)
    hp, d0 = g.f(1, "hp"), (g.f(1, "x") - g.f(0, "x")) / 16
    step(g, 20, shot=True)
    act(g)
    print(f"{name}: 相手の体力 {hp} → {g.f(1, 'hp')}、間合い {d0:.0f} → {(g.f(1, 'x') - g.f(0, 'x')) / 16:.0f}px、自分 {g.state(0)}、相手 {g.state(1)}")
    assert g.f(1, "hp") < hp, name + " が当たらない"
    gif += g.frames[::2]; rows.append(g.frames[20:20 + 48:4])
gif = [f.resize((480, 432), Image.NEAREST) for f in gif]
gif[0].save(ROOT / "review/13-president.gif", save_all=True, append_images=gif[1:], duration=30, loop=0)
out = Image.new("RGB", (12 * 162 * 2, 3 * 146 * 2), (20, 20, 30))
for r, fr in enumerate(rows):
    for i, f in enumerate(fr):
        out.paste(f.resize((320, 288), Image.NEAREST), (i * 324, r * 292))
out.save(ROOT / "review/13-president.png")
print("review/13-president.gif", len(gif), "コマ")
