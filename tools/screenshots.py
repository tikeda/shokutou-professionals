"""README に載せる主要な画面を、実際の ROM を動かして撮る。docs/screenshots/ に 3 倍の PNG を書く。
物語の結末にあたる場面は撮らない。"""
from PIL import Image
from play import Game, no_cpu, ROOT, SC_SELECT

OUT = ROOT / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)


def save(g, name):
    g.pb.screen.image.convert("RGB").resize((480, 432), Image.NEAREST).save(OUT / f"{name}.png")
    print(name)


def ko(g):
    g.set_f(1, "hp", 1)
    for _ in range(300):
        if g.u8("round_state") != 1:
            break
        no_cpu(g); g.hold("right" if (g.f(1, "x") - g.f(0, "x")) / 16 > 20 else "b"); g.run(1); g.hold(); no_cpu(g); g.run(1)
    g.hold()


def step(g, n, *buttons):
    for _ in range(n):
        no_cpu(g); g.hold(*buttons); g.run(1)


# オープニング、タイトル、選択画面
g = Game(skip_opening=False)
seen = set()
for k in range(1400):
    g.pb.tick(1, True)
    s = g.u8("scene_now")
    if s == 2 and "roster" not in seen and g.u8("mus_step") >= 80 + 20:      # デザイナーと経理が出そろったところ
        seen.add("roster"); save(g, "02-roster")
    if s == 4 and "title" not in seen:
        for _ in range(70):
            g.pb.tick(1, True)
        seen.add("title"); save(g, "01-title")
        break
g.pb.button("start", 3)
for k in range(300):
    g.pb.tick(1, True)
    if g.u8("scene_now") == SC_SELECT:
        break
g.pb.tick(60, True)
for _ in range(2):
    g.pb.button("right", 3); g.pb.tick(30, True)
save(g, "03-select")
g.pb.stop(save=False)

# 対戦: 営業の強攻撃が当たった瞬間
g = Game()
for _ in range(100):
    no_cpu(g); g.run(1)
while (g.f(1, "x") - g.f(0, "x")) / 16 > 19:
    step(g, 1, "right")
step(g, 2); step(g, 1, "b")
for _ in range(40):
    step(g, 1)
    if g.f(0, "cell") == 13 and g.f(1, "hp") < 64:        # 当たって、相手が白く光った 2 フレーム後
        step(g, 2); break
save(g, "04-fight")
g.pb.stop(save=False)

# 対戦: 経理の必殺技（伝票が 2 枚飛んでいるところ）
g = Game(ch=3)
for _ in range(100):
    no_cpu(g); g.run(1)
step(g, 3, "down"); step(g, 2, "down", "right"); step(g, 2, "right"); step(g, 1, "right", "a")
for _ in range(60):
    step(g, 1)
    if sum(1 for k in range(3) if g.u8("shots", k * 8 + 3)) == 2:
        step(g, 4); break
save(g, "05-special")
g.pb.stop(save=False)

# 対戦: 法務の必殺技（構えで受け止めて、打ち返すところ）
g = Game(ch=4)
for _ in range(100):
    no_cpu(g); g.run(1)
while (g.f(1, "x") - g.f(0, "x")) / 16 > 19:
    step(g, 1, "right")
step(g, 3, "down"); step(g, 2, "down", "right"); step(g, 2, "right"); step(g, 1, "right", "a"); step(g, 7)
g.set_f(1, "state", 4); g.set_f(1, "atk", 1); g.set_f(1, "connected", 0)        # 相手に強攻撃を出させる（CPU の入力は左右しか差し込めない）
g.set_f(1, "anim", 6); g.set_f(1, "fi", 0); g.set_f(1, "ft", 0)
for _ in range(80):
    step(g, 1)
    if g.f(0, "cell") == 24 and g.f(1, "hp") < 64:
        step(g, 2); break
save(g, "06-counter")
g.pb.stop(save=False)
