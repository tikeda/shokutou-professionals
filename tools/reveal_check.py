"""最後の相手の流れを確かめる: 屋上で社長と会話 → 社長と 1 ラウンド → 倒すと像が乱れて AI が立ち上がる → AI 戦。
review/15-reveal.png（会話）と review/16-reveal-ko.png（社長を倒した後）を書く。"""
from PIL import Image
from play import Game, no_cpu, ROOT
from boss_check import win_round          # noqa（boss_check を先に 1 度走らせる）

SC_ENDING = 6          # 会話は、エンディングと同じ夜の屋上の絵を使う


def ko(g):
    g.set_f(1, "hp", 1)
    for _ in range(300):
        if g.u8("round_state") != 1:
            break
        no_cpu(g); g.hold("right" if (g.f(1, "x") - g.f(0, "x")) / 16 > 20 else "b"); g.run(1); g.hold(); no_cpu(g); g.run(1)
    assert g.f(1, "hp") == 0
    g.hold()


def lose(g):
    """負けたことにして、次のラウンドの出だしまで進める。"""
    g.set_f(0, "hp", 0); g.pb.memory[g.sym["round_state"]] = 2
    g.pb.memory[g.sym["round_t"]] = 72; g.pb.memory[g.sym["round_t"] + 1] = 1
    n = 0
    while g.u8("round_state") != 1 and n < 600:
        g.run(1); n += 1
    return n


def sheet(shots, name, cols=8):
    rows = (len(shots) + cols - 1) // cols
    out = Image.new("RGB", (cols * 164 + 4, rows * 148 + 4), (40, 40, 40))
    for i, im in enumerate(shots):
        out.paste(im, (4 + (i % cols) * 164, 4 + (i // cols) * 148))
    out.resize((out.width * 2, out.height * 2), Image.NEAREST).save(ROOT / "review" / name)


g = Game()
g.run(95)
for _ in range(3):
    win_round(g)
# 4 人目を倒す → 会話の場面 → 社長とのラウンド
ko(g)
talk, shots, n = 0, [], 0
while n < 2400:
    g.run(1); n += 1
    if g.u8("hud_on") == 0 and g.u8("scene_now") == SC_ENDING:
        talk += 1
        if talk % 60 == 30 and len(shots) < 8:
            shots.append(g.pb.screen.image.convert("RGB").copy())
    if talk and g.u8("hud_on") == 1 and g.u8("round_state") == 1:
        break
print(f"会話の場面: {talk} フレーム（{talk / 60:.0f} 秒。何も押さない場合）、その後の相手の姿 {g.f(1, 'ch')}（5 が社長）")
assert talk > 300 and g.u8("boss") == 1 and g.f(1, "ch") == 5 and g.u8("revealed") == 0
sheet(shots, "15-reveal.png", cols=4)
# 社長は社長として戦う（姿は変わらず、像も乱れない）
forms, gl = {g.f(1, "ch")}, 0
for _ in range(400):
    g.set_f(0, "hp", 64); g.set_f(1, "hp", 64); g.run(1)
    forms.add(g.f(1, "ch")); gl = max(gl, g.u8("glitch_t"))
print(f"社長とのラウンド 400 フレーム: 姿 {sorted(forms)}、像の乱れ {gl}")
assert forms == {5} and gl == 0
# 社長に負けたら、会話なしで社長からやり直す
n = lose(g)
print(f"社長に負けた後: {n} フレームで次のラウンド、相手の姿 {g.f(1, 'ch')}")
assert n < 200 and g.f(1, "ch") == 5 and g.u8("revealed") == 0
# 社長を倒す → 倒れた社長の像が乱れ、AI が自分と同じ姿で立ち上がる → 次のラウンドは AI 戦
ko(g)
forms, shots, k, won = [g.f(1, "ch")], [], 0, False
while k < 700:
    if k % 22 == 10 and len(shots) < 16:
        shots.append(g.pb.screen.image.convert("RGB").copy())
    g.run(1); k += 1
    won |= g.f(0, "state") == 9                 # 勝ちの決め（S_WIN）には入らない
    if g.f(1, "ch") != forms[-1]:
        forms.append(g.f(1, "ch"))
    if g.u8("revealed") and g.u8("round_state") == 1:
        break
print(f"社長を倒した後: 姿 {forms}、勝ちの決め {'あり' if won else 'なし'}、{k} フレームで AI とのラウンド")
assert forms == [5, 0] and not won and g.u8("revealed") == 1 and g.f(1, "ch") == g.f(0, "ch")
sheet(shots, "16-reveal-ko.png")
# AI に負けたら、AI からやり直す
n = lose(g)
print(f"AI に負けた後: {n} フレームで次のラウンド、相手の姿 {g.f(1, 'ch')}、revealed {g.u8('revealed')}")
assert n < 200 and g.u8("revealed") == 1 and g.f(1, "ch") == g.f(0, "ch")
print("review/15-reveal.png、review/16-reveal-ko.png")
