"""経理の必殺技「経費精算」（伝票を 3 枚投げる）を実際の入力で出し、当たり・ガード・削り・跳び越しを確かめる。
review/07-shots.png にコマを並べた画像を書く。"""
from PIL import Image
from play import Game, no_cpu, ROOT

CH = 3
SHOT = 8          # shot_t の大きさ: x(2) y t owner ch facing kind


def start():
    g = Game(ch=CH)
    for _ in range(100):
        no_cpu(g); g.run(1)
    assert g.u8("round_state") == 1 and g.f(0, "ch") == CH, "経理を選べない"
    return g


def step(g, n, *buttons, shot=False, enemy=None):
    for _ in range(n):
        no_cpu(g)
        if enemy is not None:
            g.pb.memory[g.sym["ai_pad"]] = enemy
        g.hold(*buttons); g.run(1, shot=shot)


def command(g):
    step(g, 3, "down"); step(g, 2, "down", "right"); step(g, 2, "right"); step(g, 1, "right", "a"); step(g, 1)
    assert g.f(0, "atk") == 3 and g.state(0) == "ATTACK", "コマンドで必殺技が出ない"


def live(g):
    return sum(1 for k in range(3) if g.u8("shots", k * SHOT + 3))


# 1. 離れた相手に 3 枚とも当たる
g = start()
hp = g.f(1, "hp"); x0 = g.f(0, "x"); gap = (g.f(1, "x") - x0) / 16
command(g)
hits, last, most, ys = 0, hp, 0, set()
for k in range(110):
    step(g, 1, shot=(k % 4 == 0 and k < 64))
    most = max(most, live(g))
    ys |= {g.u8("shots", i * SHOT + 2) for i in range(3) if g.u8("shots", i * SHOT + 3)}
    if g.f(1, "hp") < last:
        hits += 1; last = g.f(1, "hp")
print(f"距離 {gap:.0f}px: 相手の体力 {hp} → {last}（{hits} ヒット）、同時に飛んだ最大 {most} 枚、高さ {sorted(ys)}、"
      f"自分の前進 {(g.f(0, 'x') - x0) / 16:.0f}px、終了後 {g.state(0)}、残った伝票 {live(g)}")
assert hits == 3 and len(ys) == 3 and g.state(0) == "STAND" and live(g) == 0
frames = g.frames[:16]; g.frames = []

# 2. ガード: 3 枚とも防げて、削りは 1 枚 1
g = start()
hp = g.f(1, "hp")
command(g)
blocked = 0; prev = ""
for k in range(110):
    step(g, 1, enemy=0x01)              # 2P は左向きなので、後ろは右
    s = g.state(1)
    blocked += s == "BLOCK" and prev != "BLOCK"; prev = s
print(f"ガード: {blocked} 回、削り {hp} → {g.f(1, 'hp')}")
assert blocked >= 1 and hp - g.f(1, "hp") == 3

# 3. 前へ跳べば越えられる。跳ぶのが早すぎると 1 枚もらって倒れる（それでも 3 枚よりは軽い）
#    CPU の入力は左右しか差し込めないので、跳び始めの状態を直接書く
res = []
for delay in (4, 18):
    g = start()
    hp = g.f(1, "hp")
    command(g)
    for k in range(120):
        if k == delay:
            g.set_f(1, "state", 2); g.set_f(1, "vy", 72); g.set_f(1, "vx", -18)
        step(g, 1)
    res.append(hp - g.f(1, "hp"))
print(f"前へ跳んだ相手が受けた量: 早く跳ぶ {res[0]}、引きつけて跳ぶ {res[1]}")
assert res[0] <= 4 and res[1] == 0

W = 8
out = Image.new("RGB", (W * 164 + 4, 2 * 148 + 4), (40, 40, 40))
for i, im in enumerate(frames):
    out.paste(im, (4 + (i % W) * 164, 4 + (i // W) * 148))
out = out.resize((out.width * 2, out.height * 2), Image.NEAREST)
out.save(ROOT / "review" / "07-shots.png")
print("review/07-shots.png")
