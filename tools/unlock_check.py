"""AI に勝つと社長が解放され、カートリッジに残り、選択画面の 6 行目で選べることを確かめる。
社長で始めると 5 人全員と戦ってから AI が出ることも確かめる。review/10-select-6.png を書く。"""
from pathlib import Path
from PIL import Image
from play import Game, ROM, SC_SELECT
from boss_check import win_round          # noqa（boss_check を先に 1 度走らせる）

RAM = Path(str(ROM) + ".ram")
RAM.unlink(missing_ok=True)
shots = []


def shot(g):
    shots.append(g.pb.screen.image.convert("RGB").copy())


g = Game()
assert g.u8("unlocked") == 0, "最初から解放されている"
g.run(95)
for k in range(4):
    win_round(g)
assert g.u8("boss") == 1
win_round(g)                               # 社長（AI が写した姿）を倒すと、AI 戦になる
assert g.u8("revealed") == 1
win_round(g, to_title=True)
assert g.u8("unlocked") == 2, "AI に勝っても解放されない"
ended = False
for k in range(8000):                      # エンディングは A で飛ばし、タイトルは START で抜ける
    ended |= g.u8("scene_now") in (6, 7, 8)        # 対戦の前に出した選択画面の番号が残っているので、エンディングに入ってから数える
    if k % 20 == 10:
        g.pb.button("a" if g.u8("scene_now") in (6, 7, 8) else "start", 3)
    g.pb.tick(1, True)
    if ended and g.u8("scene_now") == SC_SELECT:
        break
assert g.u8("scene_now") == SC_SELECT
g.pb.tick(60, True); shot(g)
print("AI に勝った後の選択画面: unlocked", g.u8("unlocked"), "p1char", g.u8("p1char"))
assert g.u8("unlocked") == 1 and g.u8("p1char") == 5
g.pb.stop(save=True)
assert RAM.exists(), "セーブが書かれていない"

g = Game(skip_opening=False)               # 電源を入れ直す
for k in range(1500):
    if k % 20 == 10:
        g.pb.button("start", 3)
    g.pb.tick(1, True)
    if g.u8("scene_now") == SC_SELECT:
        break
print("入れ直した後: unlocked", g.u8("unlocked"))
assert g.u8("unlocked") == 1, "入れ直すと解放が消える"
g.pb.tick(60, True)
for _ in range(5):
    g.pb.button("right", 3); g.pb.tick(14, True)
g.pb.tick(20, True); shot(g)
g.pb.stop(save=False)
RAM.unlink(missing_ok=True)

g = Game(skip_opening=False)               # セーブを消すと、6 行目は出ない
for k in range(1500):
    if k % 20 == 10:
        g.pb.button("start", 3)
    g.pb.tick(1, True)
    if g.u8("scene_now") == SC_SELECT:
        break
g.pb.tick(60, True)
for _ in range(5):
    g.pb.button("right", 3); g.pb.tick(14, True)
g.pb.tick(20, True); shot(g)
assert g.u8("unlocked") == 0
g.pb.stop(save=False); RAM.unlink(missing_ok=True)

g = Game(ch=5)
g.run(95)
seen = [g.f(1, "ch")]
for k in range(5):
    assert g.u8("boss") == 0, f"{k} 勝で AI が出た"
    win_round(g); seen.append(g.f(1, "ch"))
print("社長の相手の順", seen[:5], "→ 5 勝で boss", g.u8("boss"))
assert g.u8("boss") == 1 and sorted(seen[:5]) == [0, 1, 2, 3, 4]
assert g.f(1, "ch") == 5, "社長で勝ち抜いた最後の相手が、もう 1 人の社長でない"
win_round(g)                               # もう 1 人の社長を倒すと、AI 戦になる
# 社長で AI と戦う: AI は社長の姿で現れ、その後は 5 人の姿を順に写す（人物の番号は 0〜5 の中に収まる）
forms = [g.f(1, "ch")]
for k in range(900):
    g.set_f(0, "hp", 64); g.set_f(1, "hp", 64); g.run(1)
    if g.f(1, "ch") != forms[-1]:
        forms.append(g.f(1, "ch"))
print("社長で AI と戦ったときの AI の姿", forms)
assert forms[0] == 5 and len(forms) >= 4 and all(c < 5 for c in forms[1:]), "AI の姿が人物の表の外に出た"
g.pb.stop(save=False); RAM.unlink(missing_ok=True)
out = Image.new("RGB", (480 * 3, 432))
for i, im in enumerate(shots):
    out.paste(im.resize((480, 432), Image.NEAREST), (i * 480, 0))
out.save(Path(__file__).parent.parent / "review/10-select-6.png")
print("review/10-select-6.png（左から: 解放した直後、入れ直した後に 6 行目、セーブなしで下を 5 回）")
