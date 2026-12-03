"""必殺技（下 → 前 ＋ A か B）を 3 人ぶん実際の入力で出し、当たり・ガード・削りを確かめる。
review/04-special.png にコマを並べた画像を書く。"""
from pathlib import Path
from PIL import Image
from play import Game, no_cpu, ROOT

NAMES = ["営業「飛び込み営業」", "エンジニア「強制再起動」", "デザイナー「全ボツ」"]


def start(ch):
    g = Game(ch=ch)                     # 選択画面で自分のキャラを選ぶ
    for _ in range(100):                # 始まった直後に CPU が動かないよう、止めたまま待つ
        no_cpu(g); g.run(1)
    assert g.u8("round_state") == 1 and g.f(0, "ch") == ch
    return g


def step(g, n, *buttons, shot=False, enemy=None):
    for _ in range(n):
        no_cpu(g)
        if enemy is not None:
            g.pb.memory[g.sym["ai_pad"]] = enemy
        g.hold(*buttons); g.run(1, shot=shot)


def command(g, button="a"):
    step(g, 3, "down"); step(g, 2, "down", "right"); step(g, 2, "right"); step(g, 1, "right", button); step(g, 1)


rows = []
for ch, name in enumerate(NAMES):
    g = start(ch)
    gap = 24 if ch == 1 else 52
    while (g.f(1, "x") - g.f(0, "x")) / 16 > gap:
        step(g, 1, "right")
    step(g, 3)
    hp = g.f(1, "hp"); x0 = g.f(0, "x") / 16
    command(g)
    assert g.f(0, "atk") == 3 and g.state(0) == "ATTACK", f"{name}: コマンドで必殺技が出ない（atk={g.f(0, 'atk')} {g.state(0)}）"
    hits, last, top = 0, hp, 0
    for k in range(70):
        step(g, 1, shot=(k % 3 == 0 and k < 48))
        top = max(top, g.f(0, "y") / 16)
        if g.f(1, "hp") < last:
            hits += 1; last = g.f(1, "hp")
    print(f"{name}: 相手の体力 {hp} → {last}（{hits} ヒット）、前進 {g.f(0, 'x') / 16 - x0:.0f}px、高さ {top:.0f}px、"
          f"相手 {g.state(1)}、終了後の自分 {g.state(0)}")
    assert hits >= 1 and g.state(0) == "STAND"
    rows.append(g.frames[:16]); g.frames = []
    # ガードされたとき（相手は後ろを入れっぱなし。2P は左向きなので後ろは右）
    g = start(ch)
    while (g.f(1, "x") - g.f(0, "x")) / 16 > gap:
        step(g, 1, "right")
    hp = g.f(1, "hp")
    step(g, 3, "down"); step(g, 2, "down", "right"); step(g, 2, "right"); step(g, 1, "right", "b"); step(g, 1)
    assert g.f(0, "atk") == 3, f"{name}: B でも出るはず"
    blocked = False
    for k in range(70):
        step(g, 1, enemy=0x01)          # J_RIGHT
        blocked |= g.state(1) == "BLOCK"
    print(f"    ガード: {'ガードした' if blocked else 'ガードにならない'}、削り {hp} → {g.f(1, 'hp')}")
    assert blocked and hp - g.f(1, "hp") <= 2
    # 弱が当たってからのキャンセル
    g = start(ch)
    while (g.f(1, "x") - g.f(0, "x")) / 16 > 20:
        step(g, 1, "right")
    hp = g.f(1, "hp")
    step(g, 2, "down"); step(g, 1, "down", "a"); step(g, 2, "down", "right"); step(g, 3, "right")
    mid = g.f(1, "hp")
    step(g, 1, "right", "a"); used = False
    for _ in range(72):
        step(g, 1); used |= g.f(0, "atk") == 3 and g.state(0) == "ATTACK"
    end = g.f(1, "hp")
    print(f"    弱 → 必殺技: {'キャンセルで出た' if used else '出ない'}、体力 {hp} → {mid} → {end}"
          f"{'' if end < mid else '（必殺技は届かず）'}")

W = 16
out = Image.new("RGB", (W * 164 + 4, len(rows) * 148 + 4), (40, 40, 40))
for y, fr in enumerate(rows):
    for x, im in enumerate(fr):
        out.paste(im, (4 + x * 164, 4 + y * 148))
out.save(ROOT / "review" / "04-special.png")
