"""主要な場面の静止画と、対戦の GIF を review/captures/ に書く。"""
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
from play import Game, no_cpu, ROOT

OUT = ROOT / "review" / "captures"
OUT.mkdir(parents=True, exist_ok=True)
SCALE = 4
shots = []


def big(im):
    return im.resize((160 * SCALE, 144 * SCALE), Image.NEAREST)


def save(g, name, label):
    im = g.pb.screen.image.convert("RGB").copy()
    big(im).save(OUT / f"{name}.png")
    shots.append((label, im))


def approach(g, n=40):
    for _ in range(n):
        no_cpu(g); g.hold("right"); g.run(1)
    g.hold(); no_cpu(g); g.run(2)


def until_hitstop(g, button, limit=40, guard=False):
    g.hold(button); g.run(1); g.hold()
    for _ in range(limit):
        if guard:
            g.pb.memory[g.sym["ai_t"]] = 200; g.pb.memory[g.sym["ai_pad"]] = 0x01
        else:
            no_cpu(g)
        g.run(1)
        if g.u8("hitstop"):
            g.run(2)
            return


g = Game()
g.run(25); save(g, "01-ready", "開始「出社」")
g.run(40); save(g, "02-fight", "「始業！」")
g.run(40); save(g, "03-stand", "立ち")
approach(g)
until_hitstop(g, "a"); save(g, "04-light", "弱（名刺）が当たった瞬間")
for _ in range(40):
    no_cpu(g); g.run(1)
approach(g, 10)
until_hitstop(g, "b"); save(g, "05-heavy", "強（鞄）が当たった瞬間")
for _ in range(50):
    no_cpu(g); g.run(1)
approach(g, 14)
until_hitstop(g, "b", guard=True); save(g, "06-guard", "ガードされた瞬間")
for _ in range(50):
    no_cpu(g); g.run(1)
for _ in range(22):
    no_cpu(g); g.hold("left"); g.run(1)
g.hold("up", "right"); no_cpu(g); g.run(2); g.hold("right")
for k in range(40):
    no_cpu(g)
    if k == 15: g.hold("a")
    if k == 16: g.hold()
    g.run(1)
    if g.u8("hitstop"):
        g.run(2); break
save(g, "07-jump-attack", "ジャンプ攻撃")
g.set_f(1, "hp", 1)
for _ in range(60):
    no_cpu(g); g.run(1)
approach(g, 20)
g.hold("b"); g.run(1); g.hold()
for _ in range(60):
    g.run(1)
    if g.u8("round_state") == 2:
        break
g.run(34); save(g, "08-ko-fly", "KO で吹っ飛ぶ")
g.run(70); save(g, "09-ko", "「ＫＯ！」")
g.run(120); save(g, "10-win", "勝ち「定時退社」")

# エンジニアを操作（選択画面で選ぶ）
g2 = Game(ch=1)
g2.run(95)
approach(g2)
until_hitstop(g2, "b"); save(g2, "11-engineer-heavy", "エンジニアの強（ノート PC）")

# デザイナーを操作（選択画面で選ぶ。相手は営業）
g5 = Game(ch=2)
g5.run(30); save(g5, "12-designer-ready", "デザイナー 対 営業")
g5.run(70)
approach(g5)
until_hitstop(g5, "a"); save(g5, "13-designer-light", "デザイナーの弱（ヒール）")
for _ in range(40):
    no_cpu(g5); g5.run(1)
approach(g5, 10)
until_hitstop(g5, "b"); save(g5, "14-designer-heavy", "デザイナーの強（回し蹴り）")
g5.set_f(1, "hp", 1)
for _ in range(50):
    no_cpu(g5); g5.run(1)
approach(g5, 16)
g5.hold("b"); g5.run(1); g5.hold()
for _ in range(60):
    g5.run(1)
    if g5.u8("round_state") == 2:
        break
g5.run(230); save(g5, "15-designer-win", "デザイナーの勝ち")

# 一覧
cols = 4
rows = (len(shots) + cols - 1) // cols
s = 3
sheet = Image.new("RGB", (cols * (160 * s + 12) + 12, rows * (144 * s + 12) + 12), (28, 26, 40))
for i, (_, im) in enumerate(shots):
    y, x = divmod(i, cols)
    sheet.paste(im.resize((160 * s, 144 * s), Image.NEAREST), (12 + x * (160 * s + 12), 12 + y * (144 * s + 12)))
sheet.save(OUT / "00-overview.png")

# 対戦の GIF（CPU 戦 12 秒、30fps）
g3 = Game()
g3.run(10)
frames = []
for n in range(12 * 60):
    if g3.u8("round_state") == 1:
        k = n % 96
        if k in (30, 31, 44, 45): g3.hold("a")
        elif k in (50, 51, 80, 81): g3.hold("b")
        elif k in (60, 61): g3.hold("up", "right")
        elif k < 28 or 62 <= k < 76: g3.hold("right")
        else: g3.hold()
    else:
        g3.hold()
    g3.run(1)
    if n % 2 == 0:
        frames.append(g3.pb.screen.image.convert("RGB").resize((320, 288), Image.NEAREST))
frames[0].save(OUT / "fight.gif", save_all=True, append_images=frames[1:], duration=33, loop=0, optimize=False)
print("\n".join(f"{i + 1:02d} {l}" for i, (l, _) in enumerate(shots)))

# ステージごとの画面（SELECT で選択画面へ戻って始め直すたびに、別のステージが選ばれる）
NAMES = ["rooftop", "office", "station"]
g4 = Game()
seen = {}
for _ in range(40):
    g4.run(100)
    approach(g4, 30)
    until_hitstop(g4, "b")
    st = g4.u8("stage")
    if st not in seen:
        seen[st] = g4.pb.screen.image.convert("RGB").copy()
        big(seen[st]).save(OUT / f"stage-{NAMES[st]}.png")
    if len(seen) == len(NAMES):
        break
    g4.hold("select"); g4.run(45); g4.hold(); g4.run(30)
    g4.choose()
row = Image.new("RGB", (len(seen) * (480 + 12) + 12, 432 + 24), (28, 26, 40))
for i, k in enumerate(sorted(seen)):
    row.paste(seen[k].resize((480, 432), Image.NEAREST), (12 + i * 492, 12))
row.save(OUT / "00-stages.png")
print("stages captured:", [NAMES[k] for k in sorted(seen)])
