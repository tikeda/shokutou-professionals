"""オープニングからタイトル、START で選択画面、A で対戦に入るまでを動かして確かめ、review/ に画像と GIF を書く。"""
from pathlib import Path
from PIL import Image
from play import Game, ROOT

g = Game(skip_opening=False)
frames, stills = [], {}
WANT = {60: "1 行目", 200: "2 行目", 300: "3 行目", 420: "4 行目", 560: "見出し", 600: "営業", 650: "エンジニア", 720: "3 人",
        760: "白", 772: "タイトル（出はじめ）", 800: "タイトル", 830: "点滅"}
for k in range(900):
    g.pb.tick(1, True)
    if k % 2 == 0:
        frames.append(g.pb.screen.image.convert("RGB").copy())
    if k in WANT:
        stills[k] = g.pb.screen.image.convert("RGB").copy()
step = g.pb.memory[g.sym["mus_step"]] | g.pb.memory[g.sym["mus_step"] + 1] << 8
print("900 フレーム後の曲の位置", step, "（112〜175 ならタイトルの繰り返しに入っている）")
assert 112 <= step < 176 and g.f(0, "hp") == 0
g.pb.button("start", 3)
for k in range(200):
    g.pb.tick(1, True)
    if k % 2 == 0 and k < 120:
        frames.append(g.pb.screen.image.convert("RGB").copy())
assert g.u8("scene_now") == 5 and g.u8("hud_on") == 0, "START で選択画面に入らない"
g.pb.button("a", 3); g.pb.tick(10, True)      # 人を決める
g.pb.button("a", 3)                            # 難易度を決める
for k in range(200):
    g.pb.tick(1, True)
assert g.f(0, "hp") and g.u8("hud_on") == 1, "選択画面の A（人 → 難易度）で対戦に入らない"
print("START で選択画面、A を 2 回（人 → 難易度）で対戦が始まった（round_state", g.u8("round_state"), "）")
stills[9999] = g.pb.screen.image.convert("RGB").copy()
cols = 5
keys = sorted(stills)
rows = (len(keys) + cols - 1) // cols
out = Image.new("RGB", (cols * 324 + 4, rows * 292 + 4), (40, 40, 40))
for i, k in enumerate(keys):
    out.paste(stills[k].resize((320, 288), Image.NEAREST), (4 + (i % cols) * 324, 4 + (i // cols) * 292))
out.save(ROOT / "review" / "05-opening.png")
big = [f.resize((320, 288), Image.NEAREST) for f in frames]
big[0].save(ROOT / "review" / "opening.gif", save_all=True, append_images=big[1:], duration=33, loop=0)
# 飛ばした場合: START 1 回でタイトルへ飛ぶ
g = Game(skip_opening=False)
g.run(100); g.pb.button("start", 3); g.run(40)
step = g.pb.memory[g.sym["mus_step"]] | g.pb.memory[g.sym["mus_step"] + 1] << 8
assert 112 <= step < 176 and g.f(0, "hp") == 0, step
print("途中で START: タイトルへ飛んだ（曲の位置", step, "）")
