"""選択画面で人と難易度を選び、AI に勝ってエンディングが出ることを確かめる。
review/10-select.png、review/select.gif、review/11-ending.png、review/ending.gif を書く。

確かめること: 選択画面で選んだ人と難易度が対戦に渡る／B でタイトルへ戻れる／対戦中の SELECT で選択画面へ戻る／
AI に勝つとエンディングが出て、朝日が昇り、5 人が走って画面の外へ出て、終わるとオープニングへ戻る／A で先へ送れる。
"""
from PIL import Image
from play import Game, no_cpu, ROOT, SC_SELECT, SC_ENDING, SC_DAWN, SC_END
ENDING = (SC_ENDING, SC_DAWN, SC_END)

NAMES = ["営業", "エンジニア", "デザイナー", "経理", "法務"]
LEVELS = ["やさしい", "ふつう", "むずかしい"]


def grid(shots, path, cols=4):
    rows = (len(shots) + cols - 1) // cols
    out = Image.new("RGB", (cols * 324 + 4, rows * 292 + 4), (40, 40, 40))
    for i, im in enumerate(shots):
        out.paste(im.resize((320, 288), Image.NEAREST), (4 + (i % cols) * 324, 4 + (i // cols) * 292))
    out.save(path)


def snap(g):
    return g.pb.screen.image.convert("RGB").copy()


def to_select(g):
    for k in range(1500):
        if k % 20 == 10:
            g.pb.button("start", 3)
        g.pb.tick(1, True)
        if g.u8("scene_now") == SC_SELECT:
            return
    raise AssertionError("選択画面に入れない")


def win_round(g):
    g.set_f(1, "hp", 1)
    for _ in range(300):
        if g.u8("round_state") != 1:
            break
        no_cpu(g); g.hold("right" if (g.f(1, "x") - g.f(0, "x")) / 16 > 20 else "b"); g.run(1); g.hold(); no_cpu(g); g.run(1)
    assert g.f(1, "hp") == 0, "KO できない"
    g.hold()


# ---- 選択画面 ----
g = Game(skip_opening=False)
to_select(g)
shots, gif = [], []


def press(button, n=12, keep=True):
    g.pb.button(button, 3)
    for k in range(n * 2):                           # GIF 用に、押した後を 1 コマずつ撮る
        g.pb.tick(1, True)
        if k % 2 == 0:
            gif.append(snap(g))
    if keep:
        shots.append(snap(g))


for k in range(40):
    g.pb.tick(1, True); gif.append(snap(g))
shots.append(snap(g))
for _ in range(4):
    press("right")                                   # 左右で人
press("a")                                           # A で難易度の段へ
press("right")
press("left", keep=False); press("left")
big = [f.resize((320, 288), Image.NEAREST) for f in gif]
big[0].save(ROOT / "review" / "select.gif", save_all=True, append_images=big[1:], duration=33, loop=0)
g.pb.button("left", 3); g.pb.tick(12, True)          # やさしいより左へは動かない
g.pb.button("b", 3); g.pb.tick(12, True)             # B で人を選ぶ段へ戻る
g.pb.button("right", 3); g.pb.tick(12, True)         # 法務の右は営業に回る
g.pb.button("left", 3); g.pb.tick(12, True)          # 左で法務に戻る
g.pb.button("b", 3)                                   # 人を選ぶ段の B でタイトルへ
for _ in range(120):
    g.pb.tick(1, True)
    if g.u8("scene_now") != SC_SELECT:
        break
assert g.u8("scene_now") != SC_SELECT and g.u8("hud_on") == 0, "B でタイトルへ戻らない"
print("選択画面: B でタイトルへ戻った")
to_select(g)
g.pb.tick(40, True); shots.append(snap(g))            # 戻ってきても、前に合わせた人と難易度は残らない（決めていないので）
grid(shots, ROOT / "review" / "10-select.png")
g.choose(2, 2)
print("選択画面: デザイナー・むずかしいを選んで対戦に入った（自分", NAMES[g.f(0, "ch")], "／難易度", LEVELS[g.u8("level")], "／相手", NAMES[g.f(1, "ch")], "）")
assert g.f(1, "ch") != g.f(0, "ch")
# 対戦中の SELECT で選択画面へ戻る。前に決めた人と難易度にカーソルがある
g.run(120)
g.hold("select"); g.run(3); g.hold(); g.run(30)
assert g.u8("hud_on") == 1 and g.u8("round_state") == 1, "SELECT に触れただけで選択画面へ戻った"
g.hold("select"); g.run(45); g.hold()       # 押し続けると戻る（40 フレーム）
for _ in range(120):
    g.run(1)
    if g.u8("scene_now") == SC_SELECT and g.u8("hud_on") == 0:
        break
assert g.u8("hud_on") == 0, "SELECT で選択画面へ戻らない"
g.pb.tick(40, True)
g.pb.button("a", 3); g.pb.tick(10, True)      # 人を決める
g.pb.button("a", 3)                            # 難易度を決める
for _ in range(200):
    g.pb.tick(1, False)
    if g.u8("hud_on"):
        break
g.pb.tick(10, False)
assert g.f(0, "ch") == 2 and g.u8("level") == 2 and g.u8("wins") == 0, "前に決めた人と難易度から始まっていない"
print("対戦中の SELECT: 選択画面へ戻り、そのまま A で同じ人・同じ難易度（デザイナー・むずかしい）で始まった")

# ---- エンディング ----
def to_ending(ch, lv):
    g = Game(ch=ch, level=lv)
    g.run(95)
    g.pb.memory[g.sym["wins"]] = 3                   # あと 1 勝で AI
    win_round(g)
    for _ in range(1800):                            # 会話の場面が入るので、長く待つ
        g.run(1)
        if g.u8("round_state") == 1:
            break
    assert g.u8("boss") == 1, "最後の相手が出ない"
    win_round(g)                                     # 社長を倒す
    for _ in range(700):
        g.run(1)
        if g.u8("round_state") == 1:
            break
    assert g.u8("revealed") == 1, "社長を倒しても AI 戦に進まない"
    win_round(g)
    for _ in range(700):
        g.run(1)
        if g.u8("hud_on") == 0 and g.u8("scene_now") == SC_ENDING:
            return g
    raise AssertionError("エンディングが出ない")


g = to_ending(0, 1)
frames, stills, scrolls, n, sun0, sun1, ends = [], [], [0], 0, None, 0, []
WANT = (140, 300, 700, 870, 960, 1080, 1200, 1400, 1470, 1500, 1540, 1570, 1600, 1640, 1800)
while g.u8("scene_now") in ENDING and n < 4000:
    g.run(1); n += 1
    if n % 3 == 0 and n < 2100:
        frames.append(snap(g))
    if n in WANT:
        stills.append(snap(g))
    if g.u8("scene_now") == SC_END and n % 60 == 0 and len(ends) < 3:
        ends.append(snap(g))
    if g.u8("scene_now") == SC_DAWN and sun0 is None and g.pb.memory[0xFE00]:
        sun0 = g.pb.memory[0xFE00]
    if g.u8("scene_now") == SC_DAWN:
        scrolls.append((256 - g.u8("scroll_x")) % 256)
        sun1 = g.pb.memory[0xFE00] or sun1
assert g.u8("scene_now") not in ENDING and g.u8("wins") == 0 and g.u8("boss") == 0, "エンディングからオープニングへ戻らない"
print(f"エンディング: 放っておくと {n} フレーム（{n / 60:.0f} 秒）で最後まで流れ、オープニングへ戻った")
print(f"朝日の上端: y {sun0 - 16} → {sun1 - 16}（{sun0 - sun1}px 昇った）")
assert sun0 - sun1 >= 50, "朝日が昇っていない"
run = max(v for v in scrolls if v < 240)          # 240 以上は、見出しが出るときの画面揺れ（左へ 2px）
assert run >= 160, "5 人が画面の外まで走っていない"
print(f"5 人が右へ動いた量: {run}px（160 で画面の外）")
grid(stills + ends[-1:], ROOT / "review" / "11-ending.png", cols=4)
big = [f.resize((320, 288), Image.NEAREST) for f in frames]
big[0].save(ROOT / "review" / "ending.gif", save_all=True, append_images=big[1:], duration=50, loop=0)
# ボタンで送った場合（A を押すたびに次へ進む。朝日が昇る間と、最後の見出しが出た直後は飛ばない）
g = to_ending(3, 2)
n = 0
for _ in range(200):
    g.pb.button("a", 3); g.pb.tick(20, False); n += 20
    if g.u8("scene_now") not in ENDING:
        break
assert g.u8("scene_now") not in ENDING
print(f"エンディング: A で送ると約 {n} フレーム（{n / 60:.0f} 秒）で終わる")
