"""人物（6 人）と、エフェクト・文字・飛び道具の絵を描く。

1 コマ 32x32、2.5 頭身、3 色＋透明（髪の色を別のパレットにする人は 4 色）。関節の位置からパーツを重ねて描き、
パーツごとに 1px の輪郭を付ける。顔は手で打ったドット。判定とコマの長さは art/fighters/*.json に書き出し、絵と独立に調整できる。
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "art" / "fighters"
YY, XX = np.mgrid[0:32, 0:32]


def capsule(p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = dx * dx + dy * dy
    t = np.zeros_like(XX, dtype=float) if L == 0 else np.clip(((XX - x0) * dx + (YY - y0) * dy) / L, 0, 1)
    return (XX - (x0 + t * dx)) ** 2 + (YY - (y0 + t * dy)) ** 2 <= r * r + 0.3


def ellipse(c, rx, ry):
    return ((XX - c[0]) / rx) ** 2 + ((YY - c[1]) / ry) ** 2 <= 1.0


def rect(x, y, w, h):
    return (XX >= x) & (XX < x + w) & (YY >= y) & (YY < y + h)


class Cell:
    def __init__(self):
        self.a = np.zeros((32, 32), np.uint8)

    def part(self, mask, color, outline=True):
        if outline:
            o = mask.copy()
            o[1:, :] |= mask[:-1, :]; o[:-1, :] |= mask[1:, :]
            o[:, 1:] |= mask[:, :-1]; o[:, :-1] |= mask[:, 1:]
            self.a[o] = 1
        self.a[mask] = color

    def px(self, pts, color):
        for x, y in pts:
            if 0 <= x < 32 and 0 <= y < 32:
                self.a[int(y), int(x)] = color


# 顔は手で打ったドット（右向き、15x13）。. 透明 / # 暗 / o 中間 / - 明
HEADS = {
    "sales": {
        "n": ["....#######....", "..##ooo######..", ".#oo##########.", ".####---######.", "####--------###",
              "###----------##", "###--##---##-##", "##---##---##--#", "##------------#", ".#-----------#.",
              ".#------##---#.", "..##-------##..", "....#######...."],
        "a": ["....#######....", "..##ooo######..", ".#oo##########.", ".####---######.", "####--------###",
              "###-###--###-##", "###--##---##-##", "##---##---##--#", "##------------#", ".#-----###---#.",
              ".#-----###---#.", "..##-------##..", "....#######...."],
        "h": ["....#######....", "..##ooo######..", ".#oo##########.", ".####---######.", "####--------###",
              "###----------##", "###-#-#--#-#-##", "##---#----#---#", "##------------#", ".#-----###---#.",
              ".#-----#-#---#.", "..##---###-##..", "....#######...."],
    },
    "engineer": {
        "n": ["..#..##..#.#...", ".###########.#.", "##############.", "#####-###-#####", "####--------###",
              "###-####-####-#", "###-#--###--#-#", "###-#-##-#-##-#", "##--####-####-#", ".#-----------#.",
              ".#-----##----#.", "..##-------##..", "....#######...."],
        "a": ["..#..##..#.#...", ".###########.#.", "##############.", "#####-###-#####", "####--------###",
              "###-####-####-#", "###-#--###--#-#", "###-#-##-#-##-#", "##--####-####-#", ".#----####---#.",
              ".#----####---#.", "..##-------##..", "....#######...."],
        "h": ["..#..##..#.#...", ".###########.#.", "##############.", "#####-###-#####", "####--------###",
              "###-####-####-#", "###-#--###--#-#", "###-#--#-#--#-#", "##--####-####-#", ".#-----###---#.",
              ".#-----#-#---#.", "..##---###-##..", "....#######...."],
    },
}
HEADS["designer_old"] = {"n": [
    ".####..........", "######.####....", ".#############.", ".##############", "###############",
    "####--#--#--###", "###-###--###-##", "###--##---##-##", "##------------#", "##-oo------oo-#",
    ".#-----##----#.", "..##-------##..", "....#######...."]}
_A = [      # 経理: ひっつめたお団子（o は髪の色）と丸い眼鏡。レンズの中と口は表情ごとに打つ
    ".##.#######....", "#oo##ooooooo##.", "#oo#ooooooooo#.", ".###ooo--oooo#.", "..#oo-------o##",
    "..#-####-####-#", "..#-#--###--#-#", "..#-#--#-#--#-#", "..#--##---##--#", "..#----------#.",
    "..#----------#.", "...##------##..", ".....######...."]


def face_a(pts):
    g = [list(r) for r in _A]
    for x, y in pts:
        g[y][x] = "#"
    return ["".join(r) for r in g]


HEADS["accountant"] = {
    "n": face_a([(6, 6), (6, 7), (11, 6), (11, 7), (8, 10), (9, 10)]),
    "a": face_a([(6, 6), (6, 7), (11, 6), (11, 7), (7, 10), (8, 10), (9, 10), (8, 9), (9, 9)]),          # 口を開ける
    "w": face_a([(5, 7), (6, 7), (10, 7), (11, 7), (7, 9), (8, 10), (9, 10), (10, 9)]),                  # 目を細めて笑う
    "h": face_a([(5, 6), (6, 7), (10, 7), (11, 6), (8, 9), (9, 9), (8, 10), (9, 10)]),                   # やられ
}
HEADS["designer_m"] = {"n": [
    "....#######....", "..##ooooooo##..", ".#ooooooooooo#.", ".#############.", "####--------###",
    "###----------##", "###--##---##-##", "##---##---##--#", "##------------#", ".#--#######--#.",
    ".#-###---###-#.", "..###########..", "....#######...."]}


def face(base, edits):
    """顔の目と口を消してから描き直す（表情の差分）。"""
    g = [list(r) for r in base]
    for y in (6, 7):
        for x in (5, 6, 10, 11):
            g[y][x] = "-"
    for x in (8, 9):
        g[10][x] = "-"
    for x, y in edits:
        g[y][x] = "#"
    return ["".join(r) for r in g]


_D = [      # デザイナー: ゆるく巻いた茶髪（o は髪の色）
    "....#######....", "..##ooooooo##..", ".#ooooooooooo#.", ".#ooooo--oooo#.", "#oooo-------o##",
    "#ooo---------o#", "#ooo-##---##-o#", "#oo--##---##--#", "#oo-----------#", "#ooo---------#.",
    "#ooo----##---#.", "#oooo#-----##..", ".#ooo#.####...."]
HEADS["designer"] = {
    "n": face(_D, [(4, 6), (5, 6), (6, 6), (9, 6), (10, 6), (11, 6), (6, 7), (11, 7), (8, 10), (9, 10), (10, 9)]),   # 半目
    "a": face(_D, [(4, 5), (5, 5), (6, 5), (9, 4), (10, 4), (11, 4), (5, 7), (6, 7), (10, 7), (11, 7),
                   (7, 10), (8, 10), (9, 10), (10, 9)]),                                                              # 片眉
    "w": face(_D, [(4, 7), (5, 7), (6, 7), (4, 8), (9, 7), (10, 7), (11, 7), (9, 8), (9, 10)]),                      # すまし
    "h": face(_D, [(5, 6), (6, 6), (5, 7), (6, 7), (10, 6), (11, 6), (10, 7), (11, 7), (4, 5), (11, 5),
                   (7, 10), (8, 10), (9, 10), (7, 11), (8, 11), (9, 11)]),                                            # やられ
}
for _k in HEADS.values():
    for _f in _k.values():
        assert len(_f) == 13 and all(len(r) == 15 for r in _f), _f

BASE = dict(head=(15, 9), chest=(15, 18), hip=(15, 23), ff=(20, 29), fb=(11, 29),
            hf=(23, 19), hb=(9, 21), item=None, item_front=False, face="n", smear=None, sw=3,
            tr=3.2, shw=4, leg_r=1.3, bag=(7, 5), pre=None, post=None, body=2, arm=2, hair=2,
            outfit=None, legs=None, item_kind=None)


SMEAR = 5      # 振りの軌跡。体とは別の OBJ に分けて、火花と同じ黄色で重ねる（PNG では SMEAR_RGB で塗る）
SMEAR_RGB = (248, 216, 72)


def draw(kind, **kw):
    p = dict(BASE); p.update(kw)
    c = Cell()
    hx, hy = p["head"]; cx, cy = p["chest"]; px_, py_ = p["hip"]
    outfit = p["outfit"] or ("suit" if kind == "sales" else "hoodie")
    sales = outfit == "suit"
    leg_col, shoe_col = p["legs"] or ((2, 1) if sales else (1, 3))
    item_kind = p["item_kind"] or ("bag" if sales else "laptop")

    def arm(hand, sx):
        c.part(capsule((cx + sx, cy), hand, 1.0), p["arm"])
        c.part(rect(hand[0] - 1, hand[1] - 1, 3, 3), 3)        # 大きめの拳

    def item():
        if p["item"] is None or item_kind == "none":
            return
        ix, iy = p["item"]
        if item_kind == "bag":   # 鞄
            bw, bh = p["bag"]
            c.part(rect(ix - bw // 2, iy - 2, bw, bh), 2)
            c.px([(ix - 1, iy - 3), (ix, iy - 3), (ix + 1, iy - 3)], 1)
            c.px([(ix - bw // 2, iy - 2), (ix + bw // 2, iy - 2), (ix - bw // 2, iy - 3 + bh), (ix + bw // 2, iy - 3 + bh)], 1)
            c.px([(ix, iy), (ix, iy - 1)], 3)
        else:       # ノート PC
            c.part(rect(ix - 4, iy - 2, 9, 4), 3)
            c.px([(ix - 2, iy - 1), (ix - 1, iy - 1), (ix, iy - 1), (ix + 1, iy - 1), (ix + 2, iy - 1)], 2)
            c.px([(ix, iy + 1)], 1)

    def leg(foot, sx):
        c.part(capsule((px_ + sx, py_ + 1), foot, p["leg_r"]), leg_col)
        c.part(rect(foot[0] - 2, foot[1], 5, 2), shoe_col)     # 大きめの靴

    if p["smear"] is not None:      # 振りの軌跡（輪郭なし）
        for seg in zip(p["smear"][:-1], p["smear"][1:]):
            c.part(capsule(seg[0], seg[1], 1.6), SMEAR, outline=False)
    if not p["item_front"]:
        arm(p["hb"], -p["sw"]); item()
    leg(p["fb"], -2)
    leg(p["ff"], 2)
    if p["pre"]:
        p["pre"](c, p)
    if outfit == "hoodie":         # フード
        c.part(ellipse((cx - 4, cy - 2), 2.5, 2.5), 2)
    c.part(capsule((cx, cy), (px_, py_), p["tr"]) | rect(cx - p["shw"], cy - 1, p["shw"] * 2 + 1, 3), p["body"])
    if sales:   # シャツとネクタイ
        c.px([(cx + x, cy + y) for x in (1, 2, 3) for y in (-1, 0, 1)], 3)
        c.px([(cx + 2, cy), (cx + 2, cy + 1), (cx + 2, cy + 2), (cx + 2, cy + 3)], 1)
        c.px([(cx - 1, cy + 4), (cx, cy + 4), (cx + 1, cy + 4), (cx + 2, cy + 4)], 1)      # ベルト
    elif outfit == "hoodie":       # ひもとポケット
        c.px([(cx + 1, cy - 1), (cx + 1, cy), (cx + 3, cy - 1), (cx + 3, cy)], 3)
        c.px([(cx - 1, cy + 3), (cx, cy + 3), (cx + 1, cy + 3), (cx + 2, cy + 3), (cx + 3, cy + 3)], 1)
    # 頭（手打ちのドットを置く）
    lut = {"#": 1, "o": p["hair"], "-": 3}
    for yy, row in enumerate(HEADS[kind][p["face"]]):
        for xx, ch in enumerate(row):
            x, y = hx - 7 + xx, hy - 6 + yy
            if ch != "." and 0 <= x < 32 and 0 <= y < 32:
                c.a[y, x] = lut[ch]
    if p["post"]:
        p["post"](c, p)
    if p["item_front"]:
        arm(p["hb"], -p["sw"]); item()
    arm(p["hf"], p["sw"])
    return c.a


def tie(c, p):          # なびくネクタイ
    cx, cy = p["chest"]
    c.part(capsule((cx + 1, cy), (cx - 6, cy - 3), 0.8), 1, outline=False)
    c.px([(cx - 7, cy - 4), (cx - 8, cy - 4)], 1)


def hood(c, p):         # かぶったフード
    hx, hy = p["head"]
    c.part(ellipse((hx - 1, hy - 1), 8.5, 7.6) & ~ellipse((hx + 3, hy + 1), 6.5, 6.0), 2)


def poses(kind):
    """営業: 細身で巨大な鞄。エンジニア: 小柄で猫背、フードをかぶる。"""
    s = kind == "sales"
    build = dict(tr=2.6, shw=3, bag=(13, 8), post=tie) if s else dict(tr=3.4, shw=4, post=hood)
    it = (lambda x, y: (x - 2, y + 4)) if s else (lambda x, y: (x + 1, y + 3))   # 手から持ち物への位置

    def P(hb=(9, 21), raw=False, **kw):
        if not s and not raw:       # 基準の姿勢を、猫背で脚の短い体型にずらす
            def sh(key, dx, dy):
                v = kw.get(key, BASE[key])
                kw[key] = (v[0] + dx, v[1] + dy)
            sh("head", 3, 4); sh("chest", -1, 3); sh("hip", -2, 2)
            sh("ff", -2, 0); sh("fb", -1, 0); sh("hf", 0, 3)
            hb = (hb[0] + 1, hb[1] + 3)
            if kw.get("item"):
                kw["item"] = (kw["item"][0], kw["item"][1] + 3)
        kw.setdefault("item", it(*hb))
        return draw(kind, hb=hb, **build, **kw)
    cells = [
        P(),                                                                        # 0 idle a
        P(head=(15, 10), chest=(15, 19), hf=(23, 20), hb=(9, 22)),                 # 1 idle b（息で沈む）
        P(ff=(21, 29), fb=(10, 29)),                                                # 2 walk
        P(head=(15, 8), chest=(15, 17), hip=(15, 22), ff=(17, 29), fb=(14, 27)),   # 3
        P(ff=(12, 29), fb=(19, 29)),                                                # 4
        P(head=(15, 8), chest=(15, 17), hip=(15, 22), ff=(15, 27), fb=(16, 29)),   # 5
        P(head=(15, 7), chest=(15, 16), hip=(15, 21), ff=(20, 25), fb=(11, 26), hf=(23, 12), hb=(7, 13)),   # 6 jump up
        P(head=(15, 8), chest=(15, 17), hip=(15, 22), ff=(19, 29), fb=(12, 27), hf=(24, 14), hb=(6, 13)),   # 7 fall
        P(head=(12, 9), chest=(14, 17), hip=(16, 22), ff=(28, 26), fb=(12, 26), hf=(20, 17), hb=(6, 14), face="a"),  # 8 jump atk
    ]
    if s:   # 弱: 名刺を突き出す
        cells += [
            P(head=(13, 9), chest=(14, 18), hf=(17, 17)),                                           # 9
            P(head=(19, 10), chest=(18, 18), hip=(16, 23), ff=(23, 29), hf=(28, 17), face="a"),     # 10
            P(head=(17, 9), chest=(16, 18), hf=(25, 19)),                                           # 11
        ]
        c10 = cells[10]; c10[15:19, 29:32] = 3; c10[14, 29:32] = 1; c10[19, 29:32] = 1   # 名刺
        # 強: 鞄を振り抜く
        cells += [
            P(head=(11, 10), chest=(12, 19), hip=(15, 23), ff=(21, 29), fb=(10, 29), hb=(6, 13), hf=(17, 20), item=(7, 16)),   # 12 タメ
            P(head=(20, 11), chest=(19, 18), hip=(16, 23), ff=(24, 29), fb=(8, 29), hb=(26, 15), hf=(21, 22),
              item=(28, 18), item_front=True, face="a",
              smear=[(6, 9), (12, 3), (21, 2), (28, 8)]),                                                        # 13 当たり
            P(head=(20, 12), chest=(19, 19), hip=(16, 23), ff=(23, 29), fb=(9, 29), hb=(24, 22), item=(25, 26),
              item_front=True),                                                                                  # 14 戻り
            P(head=(17, 10), chest=(16, 19), hb=(20, 22), item=(21, 26), item_front=True),                      # 15
        ]
    else:   # 弱: 指で突く
        cells += [
            P(head=(13, 9), chest=(14, 18), hf=(18, 19)),
            P(head=(19, 11), chest=(18, 19), hip=(16, 23), ff=(23, 29), hf=(28, 21), face="a"),
            P(head=(17, 10), chest=(16, 18), hf=(25, 21)),
        ]
        c10 = cells[10]; c10[19:24, 31] = 3; c10[18, 30] = 3; c10[24, 30] = 3              # 打鍵の火花
        # 強: ノート PC を振り下ろす
        cells += [
            P(raw=True, head=(14, 15), chest=(14, 23), hip=(15, 25), ff=(21, 29), fb=(10, 29), hb=(8, 6), hf=(21, 6),
              item=(14, 3), item_front=True, sw=6),                                                              # 12 タメ（沈んで頭上に構える）
            P(raw=True, head=(20, 13), chest=(19, 19), hip=(16, 24), ff=(24, 29), fb=(8, 29), hb=(25, 19), hf=(26, 21),
              item=(27, 23), item_front=True, face="a",
              smear=[(12, 2), (21, 2), (28, 8), (30, 16)]),                                                      # 13 当たり
            P(raw=True, head=(20, 14), chest=(19, 20), hip=(16, 24), ff=(23, 29), fb=(9, 29), hb=(25, 24), item=(26, 27),
              item_front=True),                                                                                  # 14
            P(head=(17, 11), chest=(16, 19), hb=(20, 22), item=(21, 25), item_front=True),                      # 15
        ]
    cells += [
        P(head=(13, 10), chest=(14, 19), hf=(21, 15), hb=(19, 17), item=(22, 19) if s else (22, 17), item_front=True),  # 16 guard
        P(head=(10, 9), chest=(13, 18), hf=(20, 14), hb=(6, 18), face="h"),                                 # 17 hit a
        P(head=(8, 10), chest=(12, 19), hip=(15, 23), ff=(21, 29), fb=(13, 29), hf=(19, 13), hb=(5, 16), face="h"),     # 18 hit b
        P(raw=True, head=(8, 18), chest=(15, 21), hip=(20, 22), ff=(27, 19), fb=(27, 24), hf=(14, 13), hb=(10, 27), face="h",
          item=None),                                                                                        # 19 吹っ飛び
        P(raw=True, head=(7, 24), chest=(15, 27), hip=(21, 27), ff=(28, 28), fb=(27, 29), hf=(14, 22), hb=(13, 29), face="h",
          item=None),                                                                                        # 20 倒れ
        P(head=(15, 9), hf=(23, 6), hb=(9, 20)) if s else P(head=(15, 9), hf=(21, 9), hb=(9, 20)),         # 21 勝ち
    ]
    if s:
        w = cells[21]; w[2:6, 25:28] = 3; w[1, 25:28] = 1; w[2:6, 28] = 1            # 掲げた名刺
        cells += [      # 必殺技「飛び込み営業」: 鞄を前に構えて突っ込む
            P(head=(11, 11), chest=(12, 19), hip=(14, 23), ff=(20, 29), fb=(9, 29), hb=(8, 20), hf=(16, 20)),           # 22 沈む
            P(head=(20, 11), chest=(18, 18), hip=(15, 23), ff=(24, 29), fb=(7, 28), hb=(25, 17), hf=(22, 21),
              item=(26, 19), item_front=True, face="a", smear=[(1, 14), (8, 14)]),                                      # 23 突進 a
            P(head=(20, 11), chest=(18, 18), hip=(15, 23), ff=(19, 29), fb=(11, 27), hb=(25, 17), hf=(22, 21),
              item=(26, 19), item_front=True, face="a", smear=[(1, 20), (7, 20)]),                                      # 24 突進 b
        ]
    else:
        cells += [      # 必殺技「強制再起動」: 沈んでから、ノート PC を突き上げて跳ぶ
            P(raw=True, head=(15, 17), chest=(14, 24), hip=(14, 26), ff=(20, 29), fb=(10, 29), hb=(18, 26), hf=(22, 25),
              item=(21, 28), item_front=True),                                                                           # 22 沈む
            P(raw=True, head=(15, 13), chest=(15, 20), hip=(14, 25), ff=(18, 30), fb=(11, 29), hb=(22, 7), hf=(24, 9),
              item=(24, 4), item_front=True, face="a", smear=[(23, 28), (28, 20), (28, 10)]),                           # 23 突き上げ
        ]
    return cells


def d_flare(c, p):       # 裾の広がるワンピース
    x, y = p["hip"]
    c.part((YY >= y - 1) & (YY <= y + 5) & (np.abs(XX - x) <= 3 + (YY - y) * 0.8), 2)


def d_clutch(c, p):      # クラッチバッグ
    x, y = p["hb"]
    c.part(rect(x - 4, y + 1, 5, 3), 3)


def d_ribbon(c, p):      # 腰のリボン
    x, y = p["hip"]
    c.px([(xx, y - 1) for xx in range(x - 2, x + 3)], 1)
    c.px([(x - 4, y - 2), (x - 3, y - 1), (x - 4, y), (x - 5, y - 1)], 1)


def split_palettes(a):
    """髪（4）と服（2）が同じ 8x16 の枠に入ったら、少ないほうを輪郭色にする（1 枠 1 パレットのため）。"""
    n = 0
    for r in (0, 16):
        for c in range(0, 32, 8):
            b = a[r:r + 16, c:c + 8]
            h, w = (b == 4).sum(), (b == 2).sum()
            if h and w:
                b[b == (4 if h <= w else 2)] = 1
                n += 1
    return n


def poses_designer():
    """デザイナー: 背すじを伸ばした立ち姿、ヒールの蹴り。頭は上 16px に収める。"""
    def P(lying=False, **kw):
        k = dict(head=(15, 8), chest=(15, 17), hip=(15, 21), ff=(18, 29), fb=(13, 29), hf=(21, 16), hb=(10, 21),
                 body=2, arm=3, hair=4, tr=2.2, shw=3, leg_r=0.9, legs=(3, 2), outfit="plain", item_kind="none",
                 pre=None if lying else (lambda c, p: (d_clutch(c, p), d_flare(c, p))), post=None if lying else d_ribbon)
        if lying:
            k["tr"] = 2.8
        k.update(kw)
        return draw("designer", **k)
    cells = [
        P(),                                                                                   # 0 idle a
        P(head=(15, 9), chest=(15, 18), hf=(21, 17), hb=(10, 22)),                            # 1 idle b
        P(ff=(20, 29), fb=(11, 29)),                                                           # 2 walk
        P(ff=(17, 29), fb=(14, 27), hf=(20, 17), hb=(11, 20)),                                # 3
        P(ff=(13, 29), fb=(18, 29)),                                                           # 4
        P(ff=(15, 27), fb=(16, 29), hf=(20, 17), hb=(11, 20)),                                # 5
        P(ff=(19, 26), fb=(12, 27), hf=(23, 12), hb=(7, 13)),                                 # 6 jump up
        P(ff=(19, 29), fb=(12, 27), hf=(24, 14), hb=(6, 14)),                                 # 7 fall
        P(head=(12, 8), chest=(13, 17), ff=(28, 25), fb=(12, 26), hf=(19, 16), hb=(7, 14), face="a"),     # 8 飛び蹴り
        P(head=(14, 8), chest=(14, 17), ff=(20, 25), fb=(12, 29)),                            # 9 弱: ひざを上げる
        P(head=(12, 8), chest=(13, 17), ff=(29, 20), fb=(13, 29), hf=(18, 15), hb=(8, 18), face="a"),     # 10 ヒールで突く
        P(head=(14, 8), chest=(14, 17), ff=(23, 27), fb=(12, 29)),                            # 11
        P(head=(13, 9), chest=(13, 18), hip=(14, 22), ff=(17, 29), fb=(11, 29), hf=(9, 15), hb=(7, 19)),  # 12 強: ひねってタメ
        P(head=(11, 9), chest=(12, 18), ff=(30, 13), fb=(14, 29), hf=(8, 14), hb=(6, 20), face="a",
          smear=[(19, 27), (27, 25), (31, 19)]),                                               # 13 回し蹴り
        P(head=(13, 9), chest=(13, 18), ff=(26, 24), fb=(14, 29)),                            # 14
        P(head=(14, 8), chest=(14, 17), ff=(21, 28), fb=(12, 29)),                            # 15
        P(head=(14, 9), chest=(14, 18), hf=(20, 13), hb=(19, 17)),                            # 16 guard
        P(head=(11, 8), chest=(13, 17), hf=(20, 13), hb=(7, 17), face="h"),                   # 17 hit a
        P(head=(9, 9), chest=(12, 18), ff=(20, 29), fb=(13, 29), hf=(19, 12), hb=(6, 15), face="h"),      # 18 hit b
        P(lying=True, head=(8, 18), chest=(15, 21), hip=(20, 22), ff=(27, 19), fb=(27, 24), hf=(14, 13), hb=(10, 27), face="h"),   # 19 吹っ飛び
        P(lying=True, head=(7, 24), chest=(15, 27), hip=(21, 27), ff=(28, 28), fb=(27, 29), hf=(14, 22), hb=(13, 29), face="h"),   # 20 倒れ
        P(head=(16, 8), hf=(22, 10), hb=(10, 21), face="w"),                                  # 21 勝ち: 髪をかき上げる
        # 必殺技「全ボツ」: 回りながら進む連続蹴り
        P(head=(13, 8), chest=(13, 17), ff=(30, 17), fb=(14, 29), hf=(8, 14), hb=(6, 20), face="a",
          smear=[(18, 25), (26, 24), (31, 21)]),                                               # 22 蹴り
        P(head=(15, 8), chest=(15, 17), ff=(19, 24), fb=(15, 29), hf=(20, 14), hb=(10, 14)),  # 23 回る
    ]
    fixed = [(i, split_palettes(a)) for i, a in enumerate(cells)]
    print("designer: 髪と服が同じ枠に入って輪郭色に落としたコマ", [i for i, n in fixed if n])
    return cells


def a_skirt(c, p):       # タイトスカート
    x, y = p["hip"]
    c.part((YY >= y - 1) & (YY <= y + 4) & (np.abs(XX - x) <= 3 + (YY - y) * 0.1), 2)


def a_cardigan(c, p):    # 前を開けたカーディガン
    cx, cy = p["chest"]
    c.px([(cx + dx, cy + dy) for dx in (1, 2) for dy in range(-1, 4)], 3)


def a_calc(c, p):        # 前の手に電卓
    x, y = p["hf"]
    c.part(rect(x - 1, y - 5, 5, 6), 3)
    c.px([(x, y - 4), (x + 1, y - 4), (x + 2, y - 4)], 1)
    c.px([(x, y - 2), (x + 2, y - 2), (x, y), (x + 2, y)], 2)


def a_papers(c, p):      # 後ろの手に握った伝票
    x, y = p["hb"]
    for dx, dy in ((-2, -5), (1, -6), (3, -4)):
        c.part(capsule((x, y - 1), (x + dx, y + dy), 0.8), 3)


def poses_accountant():
    """経理: 小さな歩幅、電卓で突く・振り下ろす。必殺技は後ろの手で伝票を続けて投げる。"""
    def P(lying=False, papers=False, **kw):
        k = dict(head=(15, 8), chest=(15, 17), hip=(15, 21), ff=(17, 29), fb=(13, 29), hf=(22, 17), hb=(10, 20),
                 body=2, arm=2, hair=4, tr=2.2, shw=3, leg_r=0.9, legs=(3, 1), outfit="plain", item_kind="none",
                 pre=None if lying else a_skirt,
                 post=None if lying else (lambda c, p: (a_cardigan(c, p), a_calc(c, p), a_papers(c, p) if papers else None)))
        if lying:
            k["tr"] = 2.8
        k.update(kw)
        return draw("accountant", **k)
    cells = [
        P(),                                                                                   # 0 idle a
        P(head=(15, 9), chest=(15, 18), hf=(22, 18), hb=(10, 21)),                            # 1 idle b
        P(ff=(19, 29), fb=(12, 29)),                                                           # 2 walk
        P(ff=(17, 29), fb=(14, 28)),                                                           # 3
        P(ff=(14, 29), fb=(17, 29)),                                                           # 4
        P(ff=(16, 28), fb=(15, 29)),                                                           # 5
        P(ff=(18, 26), fb=(12, 27), hf=(23, 13), hb=(8, 14)),                                 # 6 jump up
        P(ff=(18, 29), fb=(12, 27), hf=(24, 15), hb=(7, 15)),                                 # 7 fall
        P(head=(12, 8), chest=(13, 17), ff=(27, 25), fb=(12, 26), hf=(20, 15), hb=(7, 14), face="a"),     # 8 飛び蹴り
        P(head=(14, 8), chest=(14, 17), hf=(19, 17)),                                         # 9 弱: 電卓を引く
        P(head=(17, 9), chest=(16, 17), ff=(20, 29), hf=(27, 17), face="a"),                  # 10 電卓で突く
        P(head=(16, 8), chest=(15, 17), hf=(24, 17)),                                         # 11
        P(head=(14, 9), chest=(14, 18), hf=(19, 7), hb=(9, 18)),                              # 12 強: 電卓を振りかぶる
        P(head=(18, 10), chest=(17, 18), hip=(15, 22), ff=(21, 29), fb=(11, 29), hf=(26, 21), hb=(8, 17), face="a",
          smear=[(17, 4), (24, 5), (29, 11)]),                                                 # 13 振り下ろす
        P(head=(18, 10), chest=(17, 18), hip=(15, 22), ff=(20, 29), fb=(11, 29), hf=(25, 23)),            # 14
        P(head=(16, 9), chest=(16, 18), hf=(23, 20)),                                         # 15
        P(head=(14, 9), chest=(14, 18), hf=(20, 13), hb=(18, 18)),                            # 16 guard: 電卓を顔の前に
        P(head=(11, 8), chest=(13, 17), hf=(20, 14), hb=(7, 17), face="h"),                   # 17 hit a
        P(head=(9, 9), chest=(12, 18), ff=(19, 29), fb=(13, 29), hf=(19, 13), hb=(6, 15), face="h"),      # 18 hit b
        P(lying=True, head=(8, 18), chest=(15, 21), hip=(20, 22), ff=(27, 19), fb=(27, 24), hf=(14, 13), hb=(10, 27), face="h"),   # 19 吹っ飛び
        P(lying=True, head=(7, 24), chest=(15, 27), hip=(21, 27), ff=(28, 28), fb=(27, 29), hf=(14, 22), hb=(13, 29), face="h"),   # 20 倒れ
        P(head=(15, 8), hf=(22, 8), hb=(10, 21), face="w"),                                   # 21 勝ち: 電卓を掲げる
        # 必殺技「経費精算」: 伝票を振りかぶって、続けて投げる
        P(papers=True, head=(13, 8), chest=(14, 17), hb=(6, 13), hf=(21, 18)),                # 22 振りかぶる
        P(head=(17, 9), chest=(16, 17), ff=(20, 29), hb=(27, 15), hf=(21, 20), item_front=True, face="a",
          smear=[(8, 9), (17, 8), (24, 11)]),                                                  # 23 投げる
        P(papers=True, head=(15, 8), chest=(15, 17), hb=(8, 15), hf=(21, 19)),                # 24 次の伝票をつかむ
    ]
    fixed = [(i, split_palettes(a)) for i, a in enumerate(cells)]
    print("accountant: 髪と服が同じ枠に入って輪郭色に落としたコマ", [i for i, n in fixed if n])
    return cells


_L = [      # 法務: 七三分け（o は髪の色）
    "....#######....", "..##ooooooo##..", ".#ooooooooooo#.", ".#oooooo--ooo#.", "#ooo--------o##",
    "#o-----------##", "#o---##---##-##", "##---##---##--#", "##------------#", ".#-----------#.",
    ".#------##---#.", "..##-------##..", "....#######...."]
_LE = [(5, 6), (6, 6), (5, 7), (6, 7), (10, 6), (11, 6), (10, 7), (11, 7)]
HEADS["legal"] = {
    "n": face(_L, _LE + [(8, 10), (9, 10)]),
    "a": face(_L, _LE + [(4, 5), (5, 5), (11, 5), (12, 5), (7, 10), (8, 10), (9, 10)]),      # 眉を寄せる
    "w": face(_L, [(5, 7), (6, 7), (10, 7), (11, 7), (8, 10), (9, 10), (10, 9)]),            # 目を閉じて口の端を上げる
    "h": face(_L, [(5, 7), (6, 6), (10, 6), (11, 7), (8, 9), (9, 9), (8, 10), (9, 10)]),     # やられ
}


def l_tie(c, p):         # 白いシャツとネクタイ
    cx, cy = p["chest"]
    c.px([(cx + x, cy + y) for x in (1, 2, 3) for y in (-1, 0, 1)], 3)
    c.px([(cx + 2, cy), (cx + 2, cy + 1), (cx + 2, cy + 2)], 2)


def l_book(c, p):        # 前の手に分厚い法令集
    x, y = p["hf"]
    c.part(rect(x - 2, y - 6, 7, 9), 2)
    c.px([(x + 4, y - 5 + i) for i in range(7)], 3)
    c.px([(x - 1, y - 4), (x, y - 4), (x + 1, y - 4), (x - 1, y - 2), (x, y - 2)], 3)


def poses_legal():
    """法務: 重い足どり、本の角で突く・振り下ろす。必殺技は本を構えて受け止め、打ち返す。"""
    def P(lying=False, **kw):
        k = dict(head=(14, 8), chest=(14, 17), hip=(14, 22), ff=(19, 29), fb=(10, 29), hf=(21, 18), hb=(9, 22),
                 body=1, arm=1, hair=4, tr=2.8, shw=4, leg_r=1.3, legs=(1, 1), outfit="plain", item_kind="none",
                 post=None if lying else (lambda c, p: (l_tie(c, p), l_book(c, p))))
        k.update(kw)
        return draw("legal", **k)
    cells = [
        P(),                                                                                   # 0 idle a
        P(head=(14, 9), chest=(14, 18), hf=(21, 19), hb=(9, 23)),                             # 1 idle b
        P(ff=(20, 29), fb=(9, 29)),                                                            # 2 walk
        P(ff=(17, 29), fb=(12, 28)),                                                           # 3
        P(ff=(12, 29), fb=(17, 29)),                                                           # 4
        P(ff=(15, 28), fb=(14, 29)),                                                           # 5
        P(ff=(19, 26), fb=(10, 27), hf=(22, 14), hb=(7, 15)),                                 # 6 jump up
        P(ff=(19, 29), fb=(10, 27), hf=(23, 16), hb=(6, 15)),                                 # 7 fall
        P(head=(13, 8), chest=(14, 17), ff=(19, 27), fb=(10, 26), hf=(25, 23), hb=(7, 14), face="a"),     # 8 空中: 本を下へ突き出す
        P(head=(13, 8), chest=(13, 17), hf=(18, 18)),                                         # 9 弱: 本を引く
        P(head=(16, 9), chest=(16, 17), ff=(21, 29), hf=(26, 18), face="a"),                  # 10 本の角で突く
        P(head=(15, 8), chest=(15, 17), hf=(23, 18)),                                         # 11
        P(head=(13, 9), chest=(13, 18), hf=(17, 8), hb=(8, 19)),                              # 12 強: 本を振りかぶる
        P(head=(18, 10), chest=(17, 18), hip=(15, 22), ff=(22, 29), fb=(9, 29), hf=(25, 22), hb=(8, 18), face="a",
          smear=[(15, 3), (23, 5), (28, 12)]),                                                 # 13 振り下ろす
        P(head=(18, 10), chest=(17, 18), hip=(15, 22), ff=(21, 29), fb=(9, 29), hf=(24, 24)),             # 14
        P(head=(15, 9), chest=(15, 18), hf=(22, 20)),                                         # 15
        P(head=(13, 9), chest=(13, 18), hf=(20, 14), hb=(18, 19)),                            # 16 guard: 本を顔の前に
        P(head=(10, 8), chest=(12, 17), hf=(20, 15), hb=(6, 18), face="h"),                   # 17 hit a
        P(head=(8, 9), chest=(11, 18), ff=(20, 29), fb=(12, 29), hf=(19, 14), hb=(5, 16), face="h"),      # 18 hit b
        P(lying=True, head=(8, 18), chest=(15, 21), hip=(20, 22), ff=(27, 19), fb=(27, 24), hf=(14, 13), hb=(10, 27), face="h"),   # 19 吹っ飛び
        P(lying=True, head=(7, 24), chest=(15, 27), hip=(21, 27), ff=(28, 28), fb=(27, 29), hf=(14, 22), hb=(13, 29), face="h"),   # 20 倒れ
        P(hf=(22, 9), hb=(9, 21), face="w"),                                                  # 21 勝ち: 本を掲げる
        # 必殺技「差し止め」: 本を両手で前に構える。殴られると受け止めて、振り抜いて返す
        P(head=(13, 9), chest=(13, 18), hf=(19, 17)),                                         # 22 腰を落とす
        P(head=(14, 9), chest=(15, 18), ff=(21, 29), fb=(8, 29), hf=(24, 16), hb=(21, 20), item_front=True, face="a"),   # 23 構える
        P(head=(19, 10), chest=(18, 18), hip=(15, 22), ff=(23, 29), fb=(8, 29), hf=(27, 17), hb=(9, 16), face="a",
          smear=[(11, 8), (19, 4), (27, 8)]),                                                  # 24 打ち返す
    ]
    fixed = [(i, split_palettes(a)) for i, a in enumerate(cells)]
    print("legal: 髪と服が同じ枠に入って輪郭色に落としたコマ", [i for i, n in fixed if n])
    return cells


# 社長: 短い髪を前だけ立てる、丸い眼鏡、角のある顎。頭はほかの人より 2 段高い（15 段）ので、head の y は 2 小さく置く
HEADS["president"] = {"n": [
    ".........#.#.#.", "...#####o#o#o#.", "..#ooooooooooo#", ".#oooooooooooo#", "#ooooooooooooo#",
    "#oooooooo-o-oo#", ".#ooo-------o##", "#o---##---##-#.", ".#--#--###--##.", ".#--#-##-#-###.",
    ".#---##---##-#.", "..#----------#.", "...#----###-#..", "....##-----#...", "......#####...."]}


def p_polo(c, p):        # 襟と前立て、ベルト。裾は腰でまっすぐ切る
    cx, cy = p["chest"]; hx, hy = p["hip"]
    c.part(rect(hx - 4, hy + 2, 9, 3), 1)
    c.px([(hx - 3 + i, hy + 1) for i in range(8)], 1)
    c.px([(hx + 2, hy + 1)], 3)
    c.px([(cx + 1, cy - 2), (cx + 2, cy - 2), (cx + 3, cy - 2), (cx + 1, cy - 1), (cx + 3, cy - 1)], 3)
    c.px([(cx + 2, cy - 1), (cx + 2, cy), (cx + 2, cy + 1)], 1)


def p_sleeves(c, p):     # 半袖: 肩から二の腕の途中まで服の色。腕は 5 人と同じ細さ
    cx, cy = p["chest"]
    for hand, sx in ((p["hb"], -p["sw"]), (p["hf"], p["sw"])):
        x0, y0 = cx + sx, cy
        dx, dy = hand[0] - x0, hand[1] - y0
        n = max((dx * dx + dy * dy) ** 0.5, 1)
        k = min(3, n * 0.5)
        c.part(capsule((x0, y0), (x0 + dx * k / n, y0 + dy * k / n), 1.0), 2)


_PN = HEADS["president"]["n"]
HEADS["president"]["a"] = _PN[:11] + ["..#---##-----#.", "...#---####-#.."] + _PN[13:]      # 口を開く
HEADS["president"]["w"] = _PN[:11] + ["..#--#-----#-#.", "...#--#####-#.."] + _PN[13:]      # 口の端を上げる
HEADS["president"]["h"] = _PN[:6] + [".#ooo-##--##o##"] + _PN[7:11] + ["..#----###---#.", "...#---#-#--#.."] + _PN[13:]   # やられ
P_CHART = [(17, 30), (21, 22), (24, 26), (27, 12), (29, 16), (30, 4)]      # 必殺技「上場」の株価の線


def p_chart(c, p):       # 右肩上がりの細い折れ線と、先の矢じり。軌跡の色（別の OBJ）で出す
    for q0, q1 in zip(P_CHART[:-1], P_CHART[1:]):
        c.part(capsule(q0, q1, 0.7), SMEAR, outline=False)
    x, y = P_CHART[-1]
    c.px([(x - i, y - 1) for i in range(5)] + [(x + 1, y - 1 + i) for i in range(6)] + [(x, y + i) for i in range(5)]
         + [(x - 1, y), (x - 2, y), (x - 1, y + 1)], SMEAR)


def poses_president():
    """社長: 弱「ボーナス」は封筒を突き出す。強「買収」は両手でつかんで引き寄せる。必殺技「上場」は株価の線と跳び上がる。"""
    def P(lying=False, env=None, chart=False, **kw):
        k = dict(head=(15, 6), chest=(15, 17), hip=(15, 22), ff=(20, 29), fb=(11, 29), hf=(23, 18), hb=(10, 21),
                 body=2, arm=3, hair=4, tr=2.8, shw=4, leg_r=1.3, legs=(1, 3), outfit="plain", item_kind="none",
                 post=None if lying else (lambda c, p: (p_polo(c, p), p_sleeves(c, p), chart and p_chart(c, p))))
        k.update(kw)
        a = draw("president", **k)
        if env:                          # 封筒は拳の先に、腕より手前へ描く（腕に隠れると読めない）
            x, y = env
            a[y - 1:y + 6, x - 1:x + 9] = 1
            a[y:y + 5, x:x + 8] = 3
            for i, dy in enumerate((0, 1, 2, 3, 3, 2, 1, 0)):
                a[y + dy, x + i] = 1
        return a
    lunge = dict(head=(19, 9), chest=(18, 19), hip=(14, 23), ff=(23, 29), fb=(6, 29), item_front=True, face="a")
    rise = dict(head=(14, 8), chest=(13, 18), hip=(11, 24), ff=(14, 29), fb=(6, 29), hf=(20, 4), hb=(5, 22), face="a")
    cells = [
        P(),                                                                                   # 0 idle a
        P(head=(15, 7), chest=(15, 18), hf=(23, 19), hb=(10, 22)),                            # 1 idle b
        P(ff=(21, 29), fb=(10, 29)),                                                           # 2 walk
        P(ff=(17, 29), fb=(13, 28)),                                                           # 3
        P(ff=(12, 29), fb=(18, 29)),                                                           # 4
        P(ff=(15, 28), fb=(15, 29)),                                                           # 5
        P(hip=(15, 21), ff=(20, 25), fb=(11, 26), hf=(23, 11), hb=(7, 13)),                   # 6 jump up
        P(ff=(19, 29), fb=(12, 27), hf=(24, 14), hb=(6, 13)),                                 # 7 fall
        P(env=(22, 21), head=(12, 7), chest=(14, 17), hip=(16, 22), ff=(22, 27), fb=(12, 26), hf=(21, 23), hb=(6, 14), face="a"),   # 8 空中: 封筒を下へ突き出す
        P(env=(15, 15), head=(11, 6), chest=(11, 17), hip=(13, 21), ff=(19, 29), fb=(10, 29), hf=(14, 18), hb=(8, 21)),            # 9 弱: 体を引く
        P(env=(23, 13), head=(18, 8), chest=(17, 18), hip=(14, 22), ff=(22, 29), fb=(7, 29), hf=(22, 16), hb=(8, 19), face="a",
          smear=[(9, 13), (15, 14)]),                                                          # 10 突き出す
        P(env=(21, 14), head=(16, 7), chest=(16, 17), hf=(20, 17)),                           # 11 戻す
        P(head=(10, 7), chest=(11, 18), hip=(14, 22), ff=(20, 29), fb=(9, 29), hf=(19, 9), hb=(3, 11)),                            # 12 強: のけぞって両手を広げる
        P(hf=(28, 16), hb=(28, 20), smear=[(24, 6), (30, 9), (31, 14)], **lunge),             # 13 踏み込んでつかむ
        P(head=(10, 7), chest=(11, 18), hip=(13, 22), ff=(20, 29), fb=(8, 29), hf=(20, 17), hb=(20, 20), item_front=True, face="w",
          smear=[(31, 16), (25, 17)]),                                                         # 14 体ごと引き寄せる
        P(head=(14, 7), chest=(14, 18), hf=(21, 19)),                                         # 15 戻る
        P(head=(13, 7), chest=(13, 18), hf=(20, 12), hb=(20, 16), item_front=True),           # 16 guard: 両腕を顔の前に
        P(head=(10, 6), chest=(12, 17), hf=(20, 13), hb=(6, 17), face="h"),                   # 17 hit a
        P(head=(8, 7), chest=(11, 18), ff=(20, 29), fb=(12, 29), hf=(19, 12), hb=(5, 15), face="h"),      # 18 hit b
        P(lying=True, head=(8, 16), chest=(15, 21), hip=(20, 22), ff=(27, 19), fb=(27, 24), hf=(14, 13), hb=(10, 27), face="h"),   # 19 吹っ飛び
        P(lying=True, head=(7, 22), chest=(15, 27), hip=(21, 27), ff=(28, 28), fb=(27, 29), hf=(14, 22), hb=(13, 29), face="h"),   # 20 倒れ
        P(env=(20, 3), hf=(21, 9), hb=(10, 21), face="w"),                                    # 21 勝ち: 封筒を掲げる
        # 必殺技「上場」: 深く沈んでから、株価の線といっしょに拳を突き上げて跳ぶ
        P(head=(13, 12), chest=(12, 21), hip=(11, 25), ff=(18, 29), fb=(5, 29), hf=(17, 26), hb=(5, 24)),                          # 22 沈む
        P(chart=True, **rise),                                                                 # 23 突き上げる
        P(head=(13, 7), chest=(12, 17), hip=(12, 22), ff=(16, 25), fb=(8, 27), hf=(19, 3), hb=(6, 19), face="a"),                  # 24 跳び上がる
    ]
    fixed = [(i, split_palettes(a)) for i, a in enumerate(cells)]
    print("president: 髪と服が同じ枠に入って輪郭色に落としたコマ", [i for i, n in fixed if n])
    return cells


PALS = {"sales": [(24, 24, 56), (64, 104, 192), (248, 216, 176)],
        "engineer": [(40, 24, 48), (232, 120, 40), (248, 224, 184)],     # 橙。緑は社長に譲った（紫は経理の藤色と近い）
        "designer": [(72, 36, 44), (232, 80, 120), (252, 228, 200)],
        "accountant": [(56, 36, 64), (144, 104, 208), (252, 228, 200)],
        "legal": [(48, 32, 44), (176, 48, 64), (252, 228, 200)],
        "president": [(32, 28, 44), (16, 128, 88), (248, 220, 188)]}
HAIR = {"designer": (200, 120, 56), "accountant": (128, 96, 120), "legal": (120, 84, 64), "president": (56, 48, 64)}          # 髪の色（上半分の OBJ で服の色と入れ替える）

STAND = [9, 4, 13, 28]
COMMON = {
    "hurt": {"default": STAND, "6": [9, 3, 13, 23], "7": [9, 4, 13, 24], "8": [8, 5, 14, 20],
             "10": [10, 5, 14, 27], "13": [11, 5, 14, 27], "14": [11, 6, 14, 26], "16": [8, 5, 13, 27],
             "17": [6, 4, 13, 28], "18": [5, 5, 14, 27], "19": None, "20": None},
}
DATA = {
    "sales": {
        "stats": {"hp": 64, "walk_f": 22, "walk_b": 16, "jump_vy": 76, "jump_vx": 22, "gravity": 5},
        "anims": {
            "idle": {"frames": [[0, 24], [1, 24]], "loop": True},
            "walk": {"frames": [[2, 6], [3, 6], [4, 6], [5, 6]], "loop": True},
            "jump_up": {"frames": [[6, 255]]}, "jump_fall": {"frames": [[7, 255]]}, "jump_atk": {"frames": [[8, 255]]},
            "light": {"frames": [[9, 3], [10, 4], [11, 6]]},
            "heavy": {"frames": [[12, 9], [13, 5], [14, 8], [15, 8]]},
            "guard": {"frames": [[16, 255]]}, "hit": {"frames": [[17, 5], [18, 255]]},
            "down": {"frames": [[19, 255]]}, "lie": {"frames": [[20, 255]]}, "win": {"frames": [[21, 255]]},
            "special": {"frames": [[22, 7], [23, 4], [24, 4], [23, 4], [24, 4], [15, 14]]},
        },
        "hit": {"8": [20, 20, 11, 10], "10": [22, 11, 10, 9], "13": [19, 6, 13, 19],
                "23": [19, 10, 13, 16], "24": [19, 10, 13, 16]},
        "hurt_override": {"23": [11, 5, 14, 27], "24": [11, 5, 14, 27]},
        "special": {"from": 1, "to": 4, "land": 5, "vx": 44, "vy": 0, "rehit": 0},
        "attacks": {
            "light": {"damage": 4, "hitstop": 5, "hitstun": 14, "blockstun": 9, "push": 28, "shake": 0},
            "heavy": {"damage": 10, "hitstop": 10, "hitstun": 22, "blockstun": 15, "push": 52, "shake": 8},
            "jump_atk": {"damage": 6, "hitstop": 7, "hitstun": 17, "blockstun": 11, "push": 30, "shake": 3},
            "special": {"damage": 9, "hitstop": 9, "hitstun": 20, "blockstun": 12, "push": 40, "shake": 8, "down": 1, "chip": 1},
        },
    },
    "engineer": {
        "stats": {"hp": 64, "walk_f": 16, "walk_b": 12, "jump_vy": 72, "jump_vx": 18, "gravity": 5},
        "anims": {
            "idle": {"frames": [[0, 30], [1, 30]], "loop": True},
            "walk": {"frames": [[2, 8], [3, 8], [4, 8], [5, 8]], "loop": True},
            "jump_up": {"frames": [[6, 255]]}, "jump_fall": {"frames": [[7, 255]]}, "jump_atk": {"frames": [[8, 255]]},
            "light": {"frames": [[9, 2], [10, 4], [11, 5]]},
            "heavy": {"frames": [[12, 13], [13, 6], [14, 10], [15, 9]]},
            "guard": {"frames": [[16, 255]]}, "hit": {"frames": [[17, 5], [18, 255]]},
            "down": {"frames": [[19, 255]]}, "lie": {"frames": [[20, 255]]}, "win": {"frames": [[21, 255]]},
            "special": {"frames": [[22, 5], [23, 10], [7, 255], [15, 14]]},
        },
        "hit": {"8": [20, 20, 11, 10], "10": [22, 19, 10, 9], "13": [18, 3, 14, 26], "23": [17, 0, 14, 22]},
        "hurt_override": {"default": [8, 8, 16, 24], "6": [9, 6, 15, 22], "7": [9, 7, 15, 23], "8": [8, 8, 15, 19],
                          "10": [10, 9, 15, 23], "16": [8, 9, 15, 23], "17": [6, 8, 15, 24], "18": [5, 9, 15, 23],
                          "22": None, "23": [8, 8, 14, 24]},     # 沈んでいる間は無敵（対空に使える）
        "special": {"from": 1, "to": 2, "land": 3, "vx": 26, "vy": 64, "rehit": 0},
        "attacks": {
            "light": {"damage": 3, "hitstop": 4, "hitstun": 13, "blockstun": 8, "push": 22, "shake": 0},
            "heavy": {"damage": 14, "hitstop": 12, "hitstun": 26, "blockstun": 17, "push": 60, "shake": 10},
            "jump_atk": {"damage": 6, "hitstop": 7, "hitstun": 17, "blockstun": 11, "push": 30, "shake": 3},
            "special": {"damage": 12, "hitstop": 11, "hitstun": 22, "blockstun": 12, "push": 36, "shake": 10, "down": 1, "chip": 1},
        },
    },
}
DATA["designer"] = {
    "stats": {"hp": 64, "walk_f": 24, "walk_b": 18, "jump_vy": 80, "jump_vx": 24, "gravity": 5},
    "anims": {
        "idle": {"frames": [[0, 28], [1, 28]], "loop": True},
        "walk": {"frames": [[2, 5], [3, 5], [4, 5], [5, 5]], "loop": True},
        "jump_up": {"frames": [[6, 255]]}, "jump_fall": {"frames": [[7, 255]]}, "jump_atk": {"frames": [[8, 255]]},
        "light": {"frames": [[9, 3], [10, 4], [11, 7]]},
        "heavy": {"frames": [[12, 8], [13, 5], [14, 9], [15, 8]]},
        "guard": {"frames": [[16, 255]]}, "hit": {"frames": [[17, 5], [18, 255]]},
        "down": {"frames": [[19, 255]]}, "lie": {"frames": [[20, 255]]}, "win": {"frames": [[21, 255]]},
            "special": {"frames": [[12, 5], [22, 4], [23, 3], [22, 4], [23, 3], [15, 10]]},
    },
    "hit": {"8": [20, 20, 12, 9], "10": [21, 16, 11, 8], "13": [21, 9, 11, 14], "22": [18, 12, 14, 10]},
    "hurt_override": {"10": [7, 3, 13, 27], "13": [6, 4, 13, 26], "14": [8, 4, 13, 26], "22": [6, 4, 13, 26]},
    "special": {"from": 1, "to": 4, "land": 5, "vx": 42, "vy": 0, "rehit": 1},
    "attacks": {
        "light": {"damage": 3, "hitstop": 5, "hitstun": 14, "blockstun": 9, "push": 30, "shake": 0},
        "heavy": {"damage": 8, "hitstop": 9, "hitstun": 21, "blockstun": 14, "push": 48, "shake": 6},
        "jump_atk": {"damage": 6, "hitstop": 7, "hitstun": 17, "blockstun": 11, "push": 30, "shake": 3},
        "special": {"damage": 4, "hitstop": 6, "hitstun": 16, "blockstun": 10, "push": 8, "shake": 3, "chip": 1},
    },
}


def save_sheet(name, cells, pal, per_row=8, size=32):
    rows = (len(cells) + per_row - 1) // per_row
    img = np.zeros((rows * size, per_row * size, 4), np.uint8)
    lut = np.array([(0, 0, 0, 0)] + [c + (255,) for c in pal], np.uint8)
    for i, a in enumerate(cells):
        y, x = divmod(i, per_row)
        img[y * size:(y + 1) * size, x * size:(x + 1) * size] = lut[a]
    Image.fromarray(img, "RGBA").save(name)


DATA["accountant"] = {      # 近づかれると弱い。離れて伝票を投げる
    "stats": {"hp": 64, "walk_f": 18, "walk_b": 16, "jump_vy": 74, "jump_vx": 20, "gravity": 5},
    "anims": {
        "idle": {"frames": [[0, 26], [1, 26]], "loop": True},
        "walk": {"frames": [[2, 6], [3, 6], [4, 6], [5, 6]], "loop": True},
        "jump_up": {"frames": [[6, 255]]}, "jump_fall": {"frames": [[7, 255]]}, "jump_atk": {"frames": [[8, 255]]},
        "light": {"frames": [[9, 3], [10, 4], [11, 7]]},
        "heavy": {"frames": [[12, 10], [13, 5], [14, 9], [15, 9]]},
        "guard": {"frames": [[16, 255]]}, "hit": {"frames": [[17, 5], [18, 255]]},
        "down": {"frames": [[19, 255]]}, "lie": {"frames": [[20, 255]]}, "win": {"frames": [[21, 255]]},
        "special": {"frames": [[22, 9], [23, 5], [24, 5], [23, 5], [24, 5], [23, 5], [15, 16]]},
    },
    "hit": {"8": [20, 20, 11, 9], "10": [23, 11, 9, 8], "13": [20, 8, 12, 18]},
    "hurt_override": {"10": [10, 4, 13, 27], "13": [11, 5, 13, 27], "14": [11, 5, 13, 26],
                      "23": [10, 4, 13, 27]},
    # shot = 1: from〜to のうち 1 つおきのコマ（投げるコマ）に入るたびに、伝票を 1 枚飛ばす
    "special": {"from": 1, "to": 5, "land": 6, "vx": 0, "vy": 0, "rehit": 0, "shot": 1},
    "attacks": {
        "light": {"damage": 3, "hitstop": 4, "hitstun": 13, "blockstun": 8, "push": 30, "shake": 0},
        "heavy": {"damage": 9, "hitstop": 9, "hitstun": 21, "blockstun": 14, "push": 56, "shake": 7},
        "jump_atk": {"damage": 5, "hitstop": 7, "hitstun": 16, "blockstun": 11, "push": 30, "shake": 3},
        "special": {"damage": 4, "hitstop": 4, "hitstun": 15, "blockstun": 9, "push": 22, "shake": 2, "chip": 1},
    },
}


DATA["legal"] = {      # 動きは遅いが、一発が重く、受け止めて返す技がある
    "stats": {"hp": 64, "walk_f": 15, "walk_b": 12, "jump_vy": 70, "jump_vx": 16, "gravity": 5},
    "anims": {
        "idle": {"frames": [[0, 32], [1, 32]], "loop": True},
        "walk": {"frames": [[2, 8], [3, 8], [4, 8], [5, 8]], "loop": True},
        "jump_up": {"frames": [[6, 255]]}, "jump_fall": {"frames": [[7, 255]]}, "jump_atk": {"frames": [[8, 255]]},
        "light": {"frames": [[9, 4], [10, 4], [11, 7]]},
        "heavy": {"frames": [[12, 12], [13, 6], [14, 10], [15, 9]]},
        "guard": {"frames": [[16, 255]]}, "hit": {"frames": [[17, 5], [18, 255]]},
        "down": {"frames": [[19, 255]]}, "lie": {"frames": [[20, 255]]}, "win": {"frames": [[21, 255]]},
        # 構え（1 コマ目）で殴られなければ 2 コマ目で終わる。殴られたら 3 コマ目（打ち返し）へ飛ぶ
        "special": {"frames": [[22, 4], [23, 26], [15, 14], [24, 6], [14, 8], [15, 10]]},
    },
    "hit": {"8": [19, 15, 12, 13], "10": [23, 11, 9, 10], "13": [19, 8, 13, 20], "24": [14, 5, 18, 23]},
    "hurt_override": {"10": [9, 4, 14, 27], "13": [10, 5, 14, 27], "14": [10, 5, 14, 26],
                      "23": [9, 4, 16, 28], "24": [10, 5, 14, 27]},
    "special": {"from": 1, "to": 1, "land": 3, "vx": 0, "vy": 0, "rehit": 0, "counter": 1},
    "attacks": {
        "light": {"damage": 4, "hitstop": 5, "hitstun": 14, "blockstun": 9, "push": 30, "shake": 0},
        "heavy": {"damage": 12, "hitstop": 11, "hitstun": 24, "blockstun": 16, "push": 58, "shake": 9},
        "jump_atk": {"damage": 6, "hitstop": 7, "hitstun": 17, "blockstun": 11, "push": 30, "shake": 3},
        "special": {"damage": 11, "hitstop": 11, "hitstun": 22, "blockstun": 12, "push": 40, "shake": 10, "down": 1},
    },
}


DATA["president"] = {      # 近づいてつかむ。買収は相手を押さず、手元に残す（push が小さい）
    "stats": {"hp": 64, "walk_f": 19, "walk_b": 15, "jump_vy": 74, "jump_vx": 20, "gravity": 5},
    "anims": {
        "idle": {"frames": [[0, 30], [1, 30]], "loop": True},
        "walk": {"frames": [[2, 7], [3, 7], [4, 7], [5, 7]], "loop": True},
        "jump_up": {"frames": [[6, 255]]}, "jump_fall": {"frames": [[7, 255]]}, "jump_atk": {"frames": [[8, 255]]},
        "light": {"frames": [[9, 3], [10, 4], [11, 6]]},
        "heavy": {"frames": [[12, 11], [13, 6], [14, 12], [15, 8]]},
        "guard": {"frames": [[16, 255]]}, "hit": {"frames": [[17, 5], [18, 255]]},
        "down": {"frames": [[19, 255]]}, "lie": {"frames": [[20, 255]]}, "win": {"frames": [[21, 255]]},
        "special": {"frames": [[22, 7], [23, 10], [24, 255], [15, 14]]},
    },
    "hit": {"8": [20, 19, 12, 10], "10": [22, 11, 10, 9], "13": [22, 10, 10, 14], "23": [15, 0, 16, 24]},
    "hurt_override": {"10": [9, 4, 14, 27], "13": [10, 5, 14, 27], "14": [6, 4, 14, 27],
                      "22": None, "23": [6, 4, 14, 26], "24": [6, 3, 14, 25]},     # 沈んでいる間は無敵
    "special": {"from": 1, "to": 2, "land": 3, "vx": 24, "vy": 66, "rehit": 0},
    "attacks": {
        "light": {"damage": 4, "hitstop": 5, "hitstun": 14, "blockstun": 9, "push": 24, "shake": 0},
        "heavy": {"damage": 11, "hitstop": 12, "hitstun": 26, "blockstun": 16, "push": 4, "shake": 8},
        "jump_atk": {"damage": 6, "hitstop": 7, "hitstun": 17, "blockstun": 11, "push": 30, "shake": 3},
        "special": {"damage": 12, "hitstop": 11, "hitstun": 22, "blockstun": 12, "push": 36, "shake": 10, "down": 1, "chip": 1},
    },
}


def make_shots():
    """飛び道具（8x16 の OBJ 1 個）。左がレシート、右が封筒。色は文字と同じパレット（紺・黄・白）。"""
    a = np.zeros((16, 16), np.uint8)
    r = ["........", "..###...", ".#---#..", ".#-o-#..", ".#---#..", "..#-o-#.", "..#---#.", "..#-o-#.",
         ".#---#..", ".#-o-#..", ".#---#..", "..#---#.", "..#-#-#.", "...#.#..", "........", "........"]
    e = ["........", "........", "........", "........", "########", "#o----o#", "#-o--o-#", "#--oo--#",
         "#------#", "#------#", "########", "........", "........", "........", "........", "........"]
    lut = {".": 0, "#": 1, "o": 2, "-": 3}
    for y in range(16):
        for x in range(8):
            a[y, x] = lut[r[y][x]]
            a[y, 8 + x] = lut[e[y][x]]
    pal = [(24, 24, 56), (248, 216, 72), (248, 248, 240)]
    save_sheet(OUT / "shots.png", [a], pal, per_row=1, size=16)
    (OUT / "shots.json").write_text(json.dumps({"palette": ["%02x%02x%02x" % c for c in pal]}))


MESSAGES = {"ready": "出社", "fight": "始業！", "ko": "ＫＯ！", "win": "定時退社", "lose": "残業確定", "boss": "最終査定", "boss2": "再査定"}


def make_fx():
    """ヒット時の火花 3 コマ（16x16）。"""
    cells = []
    yy, xx = np.mgrid[0:16, 0:16]
    dx, dy = np.abs(xx - 7.5), np.abs(yy - 7.5)
    star = lambda R, k: (dx * dy < k) & (np.maximum(dx, dy) < R)
    a = np.zeros((16, 16), np.uint8); a[star(4.5, 3)] = 2; a[star(2.5, 1.5)] = 3; cells.append(a)
    a = np.zeros((16, 16), np.uint8); a[star(8, 7)] = 1; a[star(7, 3.5)] = 2; a[star(4, 2)] = 3; cells.append(a)
    a = np.zeros((16, 16), np.uint8); a[star(8, 3) & (np.maximum(dx, dy) > 4)] = 1
    a[(dx + dy > 5.5) & (dx + dy < 7) & (np.abs(dx - dy) < 1.2)] = 2; cells.append(a)
    pal = [(240, 120, 48), (248, 216, 72), (248, 248, 240)]
    save_sheet(OUT / "fx.png", cells, pal, per_row=3, size=16)
    (OUT / "fx.json").write_text(json.dumps({"palette": ["%02x%02x%02x" % c for c in pal],
                                             "guard_palette": ["2850c8", "70c8f0", "f8f8f0"]}))


def make_text():
    """画面中央に出す文字（美咲フォントを縦横 2 倍、下に 1px の影）。16x16、OBJ 用。"""
    import make_stage
    chars = "".join(dict.fromkeys("".join(MESSAGES.values())))
    g = make_stage.bdf_glyphs(ROOT / "art/fonts/misaki_gothic_2nd.bdf", chars)
    cells = []
    for ch in chars:
        a = np.zeros((16, 16), np.uint8)
        big = np.kron(np.array(g[ch], np.uint8), np.ones((2, 2), np.uint8))[:16, :16].astype(bool)
        sh = np.zeros_like(big); sh[1:, :] = big[:-1, :]; sh[:, 1:] |= big[:, :-1]
        a[sh] = 1; a[big] = 3
        cells.append(a)
    pal = [(24, 24, 56), (248, 216, 72), (248, 248, 240)]
    save_sheet(OUT / "text.png", cells, pal, per_row=16, size=16)
    (OUT / "text.json").write_text(json.dumps({"chars": chars, "messages": MESSAGES,
                                               "palette": ["%02x%02x%02x" % c for c in pal]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for kind in ("sales", "engineer", "designer", "accountant", "legal", "president"):
        hair = HAIR.get(kind)
        cells = {"designer": poses_designer, "accountant": poses_accountant, "legal": poses_legal, "president": poses_president}.get(kind, lambda: poses(kind))()
        save_sheet(OUT / f"{kind}.png", cells,
                   PALS[kind] + [hair or (1, 2, 3), SMEAR_RGB])
        d = dict(DATA[kind]); d["hurt"] = dict(COMMON["hurt"]); d["hurt"].update(d.pop("hurt_override", {}))
        d["palette"] = ["%02x%02x%02x" % c for c in PALS[kind]]
        if hair:
            d["hair"] = "%02x%02x%02x" % hair
        d["smear"] = "%02x%02x%02x" % SMEAR_RGB
        (OUT / f"{kind}.json").write_text(json.dumps(d, indent=1))
    make_fx(); make_text(); make_shots()
    print("fighter art written to", OUT)
