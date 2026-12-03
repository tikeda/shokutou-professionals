"""全キャラの立ち姿の案（5 職種の男女＋社長）。review/lineup.png に書く。

職種は服の色、男女は髪型と輪郭で分ける。色は「輪郭・肌・服・髪」の 4 色（髪と服で OBJ パレット 2 本）。
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import make_fighters as mf
from make_fighters import draw, rect, capsule, ellipse, ROOT, YY, XX

H = mf.HEADS
H["sales_f"] = {"n": [      # 横分けのボブ
    "....#######....", "..###oooo####..", ".#############.", ".######---####.", "#####-------###",
    "####---------##", "####-##---##-##", "###--##---##--#", "###-----------#", "###----------#.",
    "###-----##---#.", ".###-------##..", "..#.#######...."]}
H["engineer_f"] = {"n": [   # 染めたショート、ヘッドホン、丸めがね
    "...#########...", "..#ooooooooo#..", ".#ooooooooooo#.", "##oooo---oooo#.", "###o--------o##",
    "###-####-####-#", "###-#--###--#-#", "###-#-##-#-##-#", ".#--####-####-#", ".#-----------#.",
    ".#-----##----#.", "..##-------##..", "....#######...."]}
H["designer_m"] = {"n": [   # 流した茶髪とサングラス
    "....#######....", "..##ooooooo##..", ".#oooooooooooo#", ".#ooo---ooooo#.", "#ooo--------o#.",
    "#oo-#########-#", "#oo-####-####-#", "#o--####-####-#", "##------------#", ".#-----------#.",
    ".#-----##-#--#.", "..##-------##..", "....#######...."]}
H["accountant_f"] = {"n": [  # ひっつめ髪
    "....#######....", "..###ooo#####..", ".#############.", ".######--#####.", "####---------##",
    "###----------##", "###-###--###--#", "##---##---##--#", "##------------#", ".#-----------#.",
    ".#------#----#.", "..##-------##..", "....#######...."]}
H["accountant_m"] = {"n": [  # 緑のサンバイザー
    "....#######....", "..###########..", ".#############.", ".#ooooooooooooo", "###oooooooooooo",
    "###----------##", "###-###--###-##", "##---##---##--#", "##------------#", ".#-----------#.",
    ".#-----###---#.", "..##-------##..", "....#######...."]}
H["legal_m"] = {"n": [      # 七三分け、四角いめがね、への字口
    "....#######....", "..##oo#######..", ".#oo##########.", ".###---#######.", "###---------###",
    "###-####-####-#", "###-#--#-#--#-#", "##--####-####-#", "##------------#", ".#-----------#.",
    ".#----####---#.", "..##-------##..", "....#######...."]}
H["legal_f"] = {"n": [      # まとめ髪、四角いめがね
    ".###..#####....", "#####ooo#####..", ".#############.", ".#####----####.", "####---------##",
    "###-####-####-#", "###-#--#-#--#-#", "##--####-####-#", "##------------#", ".#-----------#.",
    ".#------##---#.", "..##-------##..", "....#######...."]}
H["boss"] = {"n": [         # はげ頭、白髪、太い眉、口ひげ
    "....#######....", "..##-------##..", ".#-----------#.", "#o------------#", "#oo-###--###--#",
    "#oo--##---##--#", "#oo-----------#", "#o----#####---#", "#o---#######--#", ".#-----###---#.",
    ".#-----------#.", "..##-------##..", "....#######...."]}
for k in ("sales_f", "engineer_f", "designer_m", "accountant_f", "accountant_m", "legal_m", "legal_f", "boss"):
    assert len(H[k]["n"]) == 13 and all(len(r) == 15 for r in H[k]["n"]), [k] + [r for r in H[k]["n"] if len(r) != 15]


def skirt(length=4, k=0.25, col=2):
    def f(c, p):
        x, y = p["hip"]
        c.part((YY >= y - 1) & (YY <= y + length) & (np.abs(XX - x) <= 3 + (YY - y) * k), col)
    return f


def pony(c, p):
    hx, hy = p["head"]
    c.part(capsule((hx - 7, hy - 2), (hx - 10, hy + 5), 1.5), 1, outline=False)


def receipts(c, p):         # 扇のように持ったレシート
    x, y = p["hf"]
    for dx, dy in ((1, -7), (4, -6), (6, -3)):
        c.part(capsule((x + 1, y), (x + dx, y + dy), 1.0), 3)
    c.px([(x + 2, y - 4), (x + 4, y - 4), (x + 5, y - 2)], 1)


def envelope(c, p):         # 封筒
    x, y = p["hb"]
    c.part(rect(x - 5, y, 6, 4), 3)
    c.px([(x - 4, y + 1), (x - 3, y + 2), (x - 2, y + 2), (x - 1, y + 1)], 1)


def calculator(c, p):       # 電卓
    x, y = p["hb"]
    c.part(rect(x - 4, y - 3, 5, 7), 1)
    c.px([(x - 3, y - 2), (x - 2, y - 2), (x - 1, y - 2)], 3)
    c.px([(x - 3, y), (x - 1, y), (x - 3, y + 2), (x - 1, y + 2)], 2)


def garters(c, p):          # ベストのボタンとアームバンド
    cx, cy = p["chest"]
    c.px([(cx + 1, cy), (cx + 1, cy + 2)], 1)
    c.px([(cx + 3, cy - 1), (cx + 3, cy), (cx + 3, cy + 1)], 3)


def book(front=True):       # 分厚い本
    def f(c, p):
        x, y = p["hf"] if front else p["hb"]
        x0 = x - 1 if front else x - 6
        c.part(rect(x0, y - 5, 7, 10), 3)
        c.part(rect(x0, y - 5, 2, 10), 2, outline=False)
        c.px([(x0 + 3, y - 3), (x0 + 4, y - 3), (x0 + 5, y - 3), (x0 + 3, y - 1), (x0 + 4, y - 1)], 1)
    return f


def necktie(c, p):
    cx, cy = p["chest"]
    c.px([(cx + 1, cy - 1), (cx + 2, cy - 1), (cx + 3, cy - 1)], 3)
    c.px([(cx + 2, cy), (cx + 2, cy + 1), (cx + 2, cy + 2)], 1)


def collar(c, p):
    cx, cy = p["chest"]
    c.px([(cx + 1, cy - 1), (cx + 2, cy - 1), (cx + 2, cy), (cx + 2, cy + 1)], 3)
    c.px([(cx - 1, cy + 4), (cx, cy + 4), (cx + 1, cy + 4), (cx + 2, cy + 4)], 1)


def boss_suit(c, p):        # 金のネクタイとボタン、ゴルフクラブ
    cx, cy = p["chest"]
    c.px([(cx + 1, cy - 2), (cx + 2, cy - 2), (cx + 3, cy - 2)], 3)
    c.px([(cx + 2, cy - 1), (cx + 2, cy), (cx + 2, cy + 1), (cx + 2, cy + 2), (cx + 1, cy), (cx + 3, cy)], 2)
    c.px([(cx + 2, cy + 4), (cx + 2, cy + 6)], 2)
    x, y = p["hf"]
    c.part(capsule((x, y + 2), (x + 3, y - 13), 0.6), 3)
    c.part(rect(x + 1, y - 16, 4, 3), 2)


def both(*fs):
    return lambda c, p: [f(c, p) for f in fs]


SKIN = (252, 228, 200)
STAND = dict(head=(15, 8), chest=(15, 17), hip=(15, 21), outfit="plain", item_kind="none", hair=4)
NEW = {
    "sales_f": ((24, 24, 56), (64, 104, 192), (104, 88, 136),
                dict(STAND, head=(15, 9), chest=(15, 18), hip=(15, 22), ff=(19, 29), fb=(12, 29), hf=(22, 18), hb=(9, 21),
                     item=(7, 25), item_kind="bag", bag=(13, 8), tr=2.3, shw=3, leg_r=0.9, legs=(3, 1), pre=skirt(), post=necktie)),
    "engineer_f": ((40, 24, 48), (64, 160, 112), (160, 104, 224),
                   dict(STAND, head=(18, 12), chest=(14, 21), hip=(13, 25), ff=(18, 29), fb=(10, 29), hf=(23, 22), hb=(10, 24),
                        item=(11, 27), item_kind="laptop", tr=3.6, shw=4, legs=(1, 3))),
    "designer_m": ((72, 36, 44), (232, 80, 120), (200, 120, 56),
                   dict(STAND, head=(16, 8), hip=(15, 22), ff=(21, 29), fb=(10, 29), hf=(23, 17), hb=(11, 23),
                        tr=2.9, shw=4, legs=(1, 2), post=collar)),
    "accountant_f": ((48, 32, 32), (232, 160, 48), (120, 88, 80),
                     dict(STAND, ff=(17, 29), fb=(13, 29), hf=(21, 17), hb=(10, 20), tr=2.4, shw=3, leg_r=0.9, legs=(3, 1),
                          pre=both(pony, envelope, skirt(5, 0.15, 1)), post=receipts)),
    "accountant_m": ((48, 32, 32), (232, 160, 48), (56, 168, 104),
                     dict(STAND, hip=(15, 22), ff=(18, 29), fb=(12, 29), hf=(21, 17), hb=(10, 20), arm=3, tr=2.5, shw=3,
                          legs=(1, 2), pre=calculator, post=both(garters, receipts))),
    "legal_m": ((36, 28, 60), (112, 80, 168), (128, 120, 160),
                dict(STAND, hip=(15, 22), ff=(17, 29), fb=(13, 29), hf=(21, 18), hb=(12, 22), tr=3.0, shw=4, legs=(2, 1),
                     post=both(necktie, book()))),
    "legal_f": ((36, 28, 60), (112, 80, 168), (128, 120, 160),
                dict(STAND, ff=(17, 29), fb=(13, 29), hf=(20, 13), hb=(10, 19), tr=2.4, shw=3, leg_r=0.9, legs=(3, 1),
                     pre=both(book(False), skirt()), post=necktie)),
    "boss": ((24, 20, 28), (224, 176, 48), (176, 176, 196),
             dict(STAND, head=(16, 7), chest=(16, 17), hip=(16, 23), ff=(21, 29), fb=(11, 29), hf=(25, 18), hb=(6, 20),
                  body=1, arm=1, tr=5.4, shw=7, leg_r=1.8, legs=(1, 2), post=boss_suit)),
}


DONE = {"sales": lambda: mf.poses("sales"), "engineer": lambda: mf.poses("engineer"), "designer": mf.poses_designer,
        "accountant": mf.poses_accountant, "legal": mf.poses_legal, "president": mf.poses_president}        # 対戦に入っている人
AI_PAL = [(16, 56, 88), (80, 216, 232), (240, 248, 248)]                    # AI の青白い色（src/game.c の ai_pal）


def render(kind, bg):
    """立ち姿を RGB にする。"""
    if kind == "ai":                    # AI は誰かの姿を写す。ここでは営業の姿で見せる
        return np.array([bg] + AI_PAL, np.uint8)[mf.poses("sales")[0]]
    if kind in DONE:
        return np.array([bg] + mf.PALS[kind] + [mf.HAIR.get(kind, bg)], np.uint8)[DONE[kind]()[0]]
    dark, wear, hair, kw = NEW[kind]
    a = draw(kind, **kw)
    mf.split_palettes(a)
    return np.array([bg, dark, wear, SKIN, hair], np.uint8)[a]


if __name__ == "__main__":
    JOBS = [("営業", "sales", "sales_f", "標準型。鞄のリーチ"), ("エンジニア", "engineer", "engineer_f", "遅いが一撃が重い"),
            ("デザイナー", "designer_m", "designer", "最速。蹴りが長い"), ("経理", "accountant_m", "accountant", "離れて伝票を投げる"),
            ("法務", "legal", "legal_f", "構えて受け、打ち返す"), ("社長", "president", None, "クリアで選べる 6 人目"),
            ("ＡＩ", "ai", None, "最後の相手。全員を写す")]
    S, BG, CARD = 6, (28, 26, 40), (44, 42, 62)
    CW, CH = 32 * S + 24, 32 * S + 16
    out = Image.new("RGB", (len(JOBS) * CW + 12, 2 * CH + 96), BG)
    d = ImageDraw.Draw(out)
    f1 = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", 24)
    f2 = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", 14)
    for i, (job, m, f, note) in enumerate(JOBS):
        x = 12 + i * CW
        d.rounded_rectangle((x, 12, x + CW - 12, 2 * CH + 84), 10, fill=CARD)
        for r, kind in enumerate((m, f)):
            if kind:
                im = Image.fromarray(render(kind, CARD)).resize((32 * S, 32 * S), Image.NEAREST)
                out.paste(im, (x + 6, 20 + r * CH if f else 20 + CH // 2))
                done = kind in DONE or kind == "ai"
                d.text((x + CW - 20, (20 + r * CH if f else 20 + CH // 2) + 4), "実装済み" if done else "案", font=f2,
                       fill=(120, 220, 150) if done else (170, 166, 190), anchor="ra")
        d.text((x + 12, 2 * CH + 24), job, font=f1, fill=(244, 240, 230))
        d.text((x + 12, 2 * CH + 58), note, font=f2, fill=(248, 216, 72))
    out.save(ROOT / "review" / "lineup.png")
    print("review/lineup.png", out.size)
