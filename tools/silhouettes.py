"""体型違いの案を、輪郭（黒一色）と色つきで並べる。review/silhouettes.png に書く。"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import make_fighters as mf
from make_fighters import draw, rect, ellipse, capsule, PALS, ROOT


tie, hood = mf.tie, mf.hood


def phones(c, p):       # 大きなヘッドホン
    hx, hy = p["head"]
    c.part(rect(hx - 9, hy - 2, 4, 7), 2)
    c.part(capsule((hx - 7, hy - 3), (hx - 2, hy - 8), 0.7) | capsule((hx - 2, hy - 8), (hx + 4, hy - 7), 0.7), 1, outline=False)


def cable(c, p):        # ぶら下がるケーブル
    cx, cy = p["chest"]
    c.part(capsule((cx - 5, cy + 2), (cx - 8, cy + 9), 0.6), 3, outline=False)


V = {
    "sales": [
        ("A 長身・前のめり", dict(head=(18, 7), chest=(16, 15), hip=(14, 20), ff=(21, 29), fb=(8, 29), hf=(25, 16), hb=(7, 19),
                           item=(6, 24), bag=(9, 6), tr=2.8, shw=4, post=tie)),
        ("B がっしり・仁王立ち", dict(head=(15, 10), chest=(15, 19), hip=(15, 24), ff=(22, 29), fb=(9, 29), hf=(25, 21), hb=(6, 22),
                             item=(5, 26), tr=4.2, shw=6, leg_r=1.8, sw=5)),
        ("C 細身・巨大な鞄", dict(head=(17, 9), chest=(17, 18), hip=(17, 23), ff=(21, 29), fb=(14, 29), hf=(24, 19), hb=(9, 19),
                          item=(7, 25), bag=(13, 8), tr=2.6, shw=3, post=tie)),
    ],
    "engineer": [
        ("A 小柄・猫背・フード", dict(head=(18, 13), chest=(14, 21), hip=(13, 25), ff=(18, 29), fb=(10, 29), hf=(22, 24), hb=(10, 24),
                              item=(12, 27), tr=3.4, shw=4, pre=None, post=hood)),
        ("B ヘッドホン・片手 PC", dict(head=(16, 10), chest=(15, 19), hip=(15, 24), ff=(20, 29), fb=(11, 29), hf=(22, 23), hb=(8, 20),
                               item=(8, 17), tr=3.0, shw=4, post=phones, pre=cable)),
        ("C ひょろ長・ポケットに手", dict(head=(17, 7), chest=(15, 15), hip=(14, 21), ff=(18, 29), fb=(11, 29), hf=(17, 20), hb=(12, 20),
                                 item=None, tr=2.5, shw=3, leg_r=1.1, post=phones)),
    ],
}
S = 8
BG = (150, 140, 170)
out = Image.new("RGB", (6 * 34 * S, 2 * 34 * S), BG)
for ci, kind in enumerate(("sales", "engineer")):
    lut = np.array([BG] + list(PALS[kind]), np.uint8)
    for vi, (label, kw) in enumerate(V[kind]):
        a = draw(kind, **kw)
        col = Image.fromarray(lut[a]).resize((32 * S, 32 * S), Image.NEAREST)
        sil = Image.fromarray(np.where(a[..., None] > 0, np.uint8(20), np.array(BG, np.uint8)).astype(np.uint8)).resize((32 * S, 32 * S), Image.NEAREST)
        out.paste(sil, ((ci * 3 + vi) * 34 * S + S, S))
        out.paste(col, ((ci * 3 + vi) * 34 * S + S, 34 * S + S))
        print(kind, label)
out.save(ROOT / "review" / "silhouettes.png")
