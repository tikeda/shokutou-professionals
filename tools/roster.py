"""対戦に入っているキャラクターの一覧を review/roster.png に書く。"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import make_fighters as mf

ROOT = mf.ROOT
FONT = "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc"
FONT_R = "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc"
BG, CARD, INK, SUB, ACC = (28, 26, 40), (44, 42, 62), (244, 240, 230), (170, 166, 190), (248, 216, 72)


def sprite(a, pal, scale, bg):
    lut = np.array([bg] + list(pal), np.uint8)
    return Image.fromarray(lut[a]).resize((32 * scale, 32 * scale), Image.NEAREST)


POSES = {"sales": lambda: mf.poses("sales"), "engineer": lambda: mf.poses("engineer"), "designer": mf.poses_designer,
         "accountant": mf.poses_accountant, "legal": mf.poses_legal, "president": mf.poses_president}
ROWS = []
for kind, name, tag, lines, sp_cell in [
    ("sales", "営業", "鞄のリーチと扱いやすさ",
     ["弱：名刺を突き出す（速い・4）", "強：巨大な鞄を振り抜く（10）", "必殺技：飛び込み営業（突進・9）"], 23),
    ("engineer", "エンジニア", "一撃の重さ",
     ["弱：指で突く（最速・3）", "強：ノート PC を振り下ろす（14）", "必殺技：強制再起動（対空の突き上げ・12）"], 23),
    ("designer", "デザイナー", "足の速さと蹴りの長さ",
     ["弱：ヒールで突く（長い・3）", "強：回し蹴り（8）", "必殺技：全ボツ（進みながら連続蹴り・4 ずつ）"], 22),
    ("accountant", "経理", "離れて戦う",
     ["弱：電卓で突く（3）", "強：電卓を振り下ろす（9）", "必殺技：経費精算（伝票を 3 枚投げる・4 ずつ）"], 23),
    ("legal", "法務", "受け止めて返す",
     ["弱：本の角で突く（4）", "強：法令集を振り下ろす（12）", "必殺技：差し止め（構えて受け、打ち返す・11）"], 23),
    ("president", "社長", "AI に勝つと選べる 6 人目",
     ["弱：ボーナス（封筒を突き出す・4）", "強：買収（踏み込んでつかむ・11）", "必殺技：上場（沈んでから跳び上がる・12）"], 23),
]:
    c = POSES[kind]()
    hair = mf.HAIR.get(kind)
    ROWS.append(dict(name=name, tag=tag, lines=lines, pal=mf.PALS[kind] + [hair or CARD, mf.SMEAR_RGB],
                     status="対戦に実装済み" + ("（髪と服でパレット 2 本）" if hair else ""), main=c[0],
                     strip=[(c[3], "歩き"), (c[10], "弱"), (c[13], "強"), (c[16], "ガード"), (c[sp_cell], "必殺技")]))

W, RH, PAD = 1180, 232, 16
img = Image.new("RGB", (W, PAD + len(ROWS) * (RH + PAD) + 40), BG)
d = ImageDraw.Draw(img)
f_name, f_tag, f_body, f_small = (ImageFont.truetype(FONT, 30), ImageFont.truetype(FONT, 18),
                                   ImageFont.truetype(FONT_R, 18), ImageFont.truetype(FONT_R, 14))
for i, r in enumerate(ROWS):
    y = PAD + i * (RH + PAD)
    d.rounded_rectangle((PAD, y, W - PAD, y + RH), 10, fill=CARD)
    img.paste(sprite(r["main"], r["pal"], 6, CARD), (PAD + 20, y + 20))
    x = PAD + 240
    d.text((x, y + 22), r["name"], font=f_name, fill=INK)
    done = r["status"].startswith("対戦")
    d.text((x, y + 66), r["tag"], font=f_tag, fill=ACC)
    for k, t in enumerate(r["lines"]):
        d.text((x, y + 100 + k * 28), t, font=f_body, fill=INK)
    d.text((x, y + RH - 32), r["status"], font=f_small, fill=(120, 220, 150) if done else SUB)
    for k, col in enumerate(r["pal"][:4] if r["pal"][3] != CARD else r["pal"][:3]):   # 使っている色
        d.rectangle((x + 330 + k * 22, y + RH - 34, x + 348 + k * 22, y + RH - 16), fill=col)
    sx = PAD + 640
    for k, (a, lab) in enumerate(r["strip"]):
        img.paste(sprite(a, r["pal"], 3, CARD), (sx + k * 102, y + 50))
        d.text((sx + k * 102 + 48, y + 160), lab, font=f_small, fill=SUB, anchor="ma")
d.text((PAD + 4, img.height - 34), "32×32px。1 パレットは 3 色＋透明。数字は与えるダメージ（体力は全員 64）。黄色い軌跡は別の OBJ で重ねている。",
       font=f_small, fill=SUB)
img.save(ROOT / "review" / "roster.png")
print("review/roster.png", img.size)
