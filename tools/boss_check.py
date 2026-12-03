"""全員に勝つと AI が出て、姿と技を切り替えながら戦うことを確かめる。review/06-boss.png を書く。"""
from PIL import Image
from play import Game, no_cpu, ROOT


def win_round(g, to_title=False):
    g.set_f(1, "hp", 1)
    for _ in range(300):
        if g.u8("round_state") != 1:
            break
        no_cpu(g); g.hold("right" if (g.f(1, "x") - g.f(0, "x")) / 16 > 20 else "b"); g.run(1); g.hold(); no_cpu(g); g.run(1)
    assert g.f(1, "hp") == 0, "KO できない"
    g.hold()
    for _ in range(1800):
        g.run(1)
        if to_title and g.u8("hud_on") == 0:
            return
        if not to_title and g.u8("round_state") == 1:
            return
    raise AssertionError("次のラウンドが始まらない")


g = Game()
g.run(95)
win_round(g); print("1 勝: wins", g.u8("wins"), "boss", g.u8("boss"), "相手", g.f(1, "ch"))
assert g.u8("boss") == 0
win_round(g); print("2 勝: wins", g.u8("wins"), "boss", g.u8("boss"), "相手", g.f(1, "ch"))
assert g.u8("boss") == 0
win_round(g); print("3 勝: wins", g.u8("wins"), "boss", g.u8("boss"), "相手", g.f(1, "ch"))
assert g.u8("boss") == 0
win_round(g); print("4 勝: wins", g.u8("wins"), "boss", g.u8("boss"), "相手の姿", g.f(1, "ch"), "（5 が社長）")
assert g.u8("boss") == 1 and g.f(1, "ch") == 5 and g.u8("revealed") == 0, "最後の相手が、まず社長として出ない"
win_round(g); print("社長を倒した後: 相手の姿", g.f(1, "ch"), "（自分は", g.f(0, "ch"), "）、revealed", g.u8("revealed"))
assert g.u8("boss") == 1 and g.u8("revealed") == 1 and g.f(1, "ch") == g.f(0, "ch"), "社長を倒しても AI 戦に進まない"
seen, specials, shots, glitches = [g.f(1, "ch")], set(), [], 0
for k in range(3200):
    if g.u8("round_state") != 1:
        break
    g.set_f(0, "hp", 64)
    g.run(1)
    if g.f(1, "ch") != seen[-1]:
        seen.append(g.f(1, "ch")); shots.append(g.pb.screen.image.convert("RGB").copy())
    if g.f(1, "atk") == 3 and g.f(1, "state") == 4:
        if g.f(1, "ch") not in specials:
            shots.append(g.pb.screen.image.convert("RGB").copy())
        specials.add(g.f(1, "ch"))
    if g.u8("glitch_t") in (5, 6) and glitches < 3:
        glitches += 1; shots.append(g.pb.screen.image.convert("RGB").copy())
    if k in (5,):
        shots.append(g.pb.screen.image.convert("RGB").copy())
print("AI の姿の移り変わり", seen[:8], "／必殺技を使った姿", sorted(specials))
assert len(set(seen)) == 5, "5 人ぶんの姿に切り替わっていない"
print("グリッチを撮った数", glitches); assert glitches
win_round(g, to_title=True)
print("AI に勝った後: 対戦を出てエンディングへ進んだ（wins", g.u8("wins"), "boss", g.u8("boss"), "）")
assert g.u8("wins") == 0 and g.u8("boss") == 0
out = Image.new("RGB", (4 * 324 + 4, ((len(shots[:16]) + 3) // 4) * 292 + 4), (40, 40, 40))
for i, im in enumerate(shots[:16]):
    out.paste(im.resize((320, 288), Image.NEAREST), (4 + (i % 4) * 324, 4 + (i // 4) * 292))
out.save(ROOT / "review" / "06-boss.png")
