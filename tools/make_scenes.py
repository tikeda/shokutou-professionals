"""オープニングとタイトルの絵を作る。

1 枚 160x144。パレットは 7 本まで（各 4 色）で、8x8 タイルごとにどのパレットを使うかを
JSON の attr（18 行 × 20 列）で決める。演出はパレット単位で行う（行ごとに現れる、白く光る）ので、
一緒に動かしたいものを同じパレットにまとめる。
  intro  : 黒地に 4 行の文。行ごとにパレット 1〜4
  roster : 3 人の立ち姿（対戦用の絵を 2 倍）。営業 1、エンジニア 2、デザイナー 3（服）と 4（髪）、見出し 5
  title  : ロゴの上段は上から 1〜4 の帯で色を変える。下段 5、PRESS START 6、街 0
ロゴの書体は Noto Sans JP Black（SIL Open Font License）。
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import make_stage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "art" / "scenes"
FONT = ROOT / "art/fonts/misaki_gothic_2nd.bdf"
LOGO_FONT = next((p for p in (Path.home() / "Library/Fonts/NotoSansJP-Black.otf", ROOT / "build/fonts/NotoSansJP-Black.otf")
                  if p.exists()), Path.home() / "Library/Fonts/NotoSansJP-Black.otf")


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Scene:
    def __init__(self, pals):
        self.pals = pals
        self.idx = np.zeros((144, 160), np.uint8)
        self.attr = np.zeros((18, 20), np.uint8)

    def region(self, tx, ty, tw, th, p):
        self.attr[ty:ty + th, tx:tx + tw] = p

    def text(self, s, x, y, scale=1, col=3, shadow=None):
        g = make_stage.bdf_glyphs(FONT, s)
        for i, ch in enumerate(s):
            if ch == "　":
                continue
            a = np.kron(np.array(g[ch], np.uint8), np.ones((scale, scale), np.uint8)).astype(bool)
            h, w = a.shape
            X = x + i * 8 * scale
            if shadow is not None:
                self.idx[y + 1:y + 1 + h, X + 1:X + 1 + w][a[:144 - y - 1, :160 - X - 1]] = shadow
            self.idx[y:y + h, X:X + w][a] = col

    def save(self, name):
        rgb = np.zeros((144, 160, 3), np.uint8)
        for ty in range(18):
            for tx in range(20):
                pal = np.array(self.pals[self.attr[ty, tx]], np.uint8)
                rgb[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = pal[self.idx[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]]
        Image.fromarray(rgb).save(OUT / f"{name}.png")
        (OUT / f"{name}.json").write_text(json.dumps(
            {"palettes": [["%02x%02x%02x" % c for c in p] for p in self.pals], "attr": self.attr.tolist()}))


# ---------------- 1. 文（make_intro は、見出しの道具をそろえた後ろに置く） ----------------


# ---------------- 2. 3 人の紹介 ----------------
def fighter_cell(name, cell=0):
    d = json.loads((ROOT / "art/fighters" / f"{name}.json").read_text())
    pal = [hexrgb(c) for c in d["palette"]] + ([hexrgb(d["hair"])] if "hair" in d else [])
    img = np.array(Image.open(ROOT / "art/fighters" / f"{name}.png").convert("RGBA"))
    c = img[(cell // 8) * 32:(cell // 8) * 32 + 32, (cell % 8) * 32:(cell % 8) * 32 + 32]
    a = np.zeros((32, 32), np.uint8)
    for i, col in enumerate(pal):
        a[(c[..., :3] == col).all(-1) & (c[..., 3] > 127)] = i + 1
    return a, pal


def make_roster(people, name, shadow=None):
    """出勤者の紹介を 1 画面に 2 人ずつ。パレットは 0 地と床、1・2 が服、3・4 が髪、5 が見出し。
    shadow に (絵, 名札) を渡すと、最後の枠に黒い影だけの人を足す（まだ選べない人の予告）。"""
    BG = (40, 36, 88)
    cells = [fighter_cell(k) for k, _ in people]
    if shadow:
        SH = (12, 10, 36)                           # 影: 地より暗い 1 色。名札の白だけ残す
        cells.append((np.where(shadow[0] > 0, 1, 0).astype(np.uint8), [SH, SH, (248, 248, 248)]))
        people = people + [("", shadow[1])]
    pals = [[BG, (88, 80, 152), (136, 128, 200), (248, 248, 248)]]
    none = [[BG] * 4] * (2 - len(cells))            # 1 人だけの画面でも、パレットの番号はそろえる
    pals += [[BG] + c[1][:3] for c in cells] + none
    pals += [[BG, c[1][0], c[1][3], c[1][2]] if len(c[1]) > 3 else [BG] * 4 for c in cells] + none
    pals += [[BG, (16, 12, 48), (248, 216, 72), (248, 248, 248)]]
    sc = Scene(pals)
    sc.region(0, 1, 20, 2, 5)
    sc.text("本日の出勤者", 32, 8, scale=2, col=2, shadow=1)
    sc.region(0, 14, 20, 4, 0)                      # 床
    sc.idx[112:144] = 1
    for y in (112, 113, 120, 132):
        sc.idx[y] = 2
    mixed = 0
    for i, ((a, _), (_, label)) in enumerate(zip(cells, people)):
        ys, xs = np.where(a > 0)
        big = np.kron(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], np.ones((2, 2), np.uint8))
        x0, cw = (160 - len(people) * 80) // 2 + i * 80, 80
        sc.region(x0 // 8, 4, 10, 10, 1 + i)
        sc.text(label, x0 + (cw - len(label) * 8) // 2, 32, col=3)
        h, w = big.shape
        assert h <= 64 and w <= cw, (label, w, h)
        X, Y = x0 + (cw - w) // 2, 112 - h
        sc.idx[Y:Y + h, X:X + w] = big
        for ty in range(5, 14):                    # 髪の色（4）は別パレット。1 タイルに服の色と両方あれば少ないほうを輪郭色にする
            for tx in range(x0 // 8, x0 // 8 + 10):
                t = sc.idx[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                if (t == 4).any():
                    if (t == 2).any():
                        t[t == (4 if (t == 4).sum() <= (t == 2).sum() else 2)] = 1
                        mixed += 1
                    if (t == 4).any():
                        sc.attr[ty, tx] = 3 + i
                        t[t == 4] = 2
    print(name, ": 髪と服が同じタイルに入って輪郭色に落とした数", mixed)
    sc.save(name)


# ---------------- 3. タイトル ----------------
def dilate(m):
    d = m.copy()
    d[1:] |= m[:-1]; d[:-1] |= m[1:]; d[:, 1:] |= m[:, :-1]; d[:, :-1] |= m[:, 1:]
    d[1:, 1:] |= m[:-1, :-1]; d[1:, :-1] |= m[:-1, 1:]; d[:-1, 1:] |= m[1:, :-1]; d[:-1, :-1] |= m[1:, 1:]
    return d


def logo_mask(s, size, shear=0.18, gap=0, font=None):
    f = ImageFont.truetype(str(font or LOGO_FONT), size)
    W, H = int(size * len(s) * 1.3 + 60), int(size * 1.7)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    x = 24
    for ch in s:
        d.text((x, 0), ch, font=f, fill=255)
        x += d.textlength(ch, font=f) + gap
    im = im.transform(im.size, Image.AFFINE, (1, shear, -shear * H / 2, 0, 1, 0), Image.BICUBIC)
    a = np.array(im) > 120
    ys, xs = np.where(a)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def stamp(sc, m, x, y, fill, outline, shadow, sh=2):
    h, w = m.shape
    pad = 4
    M = np.zeros((h + 2 * pad, w + 2 * pad), bool)
    M[pad:pad + h, pad:pad + w] = m
    D = dilate(M)
    S = np.roll(D, (sh, sh), (0, 1))
    v = sc.idx[y - pad:y + h + pad, x - pad:x + w + pad]
    v[S] = shadow
    v[D] = outline
    if isinstance(fill, int):
        v[M] = fill
    else:
        F = np.zeros_like(M, np.uint8); F[pad:pad + h, pad:pad + w] = fill
        v[M] = F[M]


BOLD_FONT = LOGO_FONT.with_name("NotoSansJP-Bold.otf")      # 小さい字は Black だと画数の多い漢字がつぶれるので、1 段細い Bold を使う


def headline(sc, s, y, max_w, max_h, hi=3, lo=2, outline=1, x=None, shear=0.18, gap=1, font=None):
    """見出しをロゴと同じ作りで置く: 太字の斜体、縁取り、上下 2 色の塗り、右下に落とした影。
    枠（max_w x max_h。縁と影を含む）に収まるいちばん大きい字にする。x を省くと左右中央。戻り値は字面の (幅, 高さ)。"""
    for size in range(40, 8, -1):
        m = logo_mask(s, size, shear=shear, gap=gap, font=font)
        if m.shape[0] + 4 <= max_h and m.shape[1] + 4 <= max_w:
            break
    h, w = m.shape
    fill = np.where(np.arange(h)[:, None] < h * 0.5, hi, lo) * np.ones((1, w), np.uint8)
    stamp(sc, m, (160 - w) // 2 - 1 if x is None else x, y + 1, fill.astype(np.uint8), outline, outline, sh=1)
    return w, h


def make_intro():
    K = (0, 0, 0)
    line = [K, (48, 56, 104), (152, 160, 200), (248, 248, 248)]
    sc = Scene([[K] * 4, line, line, line, [K, (152, 24, 32), (248, 216, 72), (248, 248, 248)]])
    for p, (s, row) in enumerate([("２０ＸＸ年", 1), ("職能を極めた者が", 5), ("仕事の誇りを懸けて", 9), ("いま拳を交える", 13)], 1):
        sc.region(0, row, 20, 2, p)
        sc.text(s, (160 - len(s) * 16) // 2, row * 8, scale=2, col=2 if p == 4 else 3, shadow=1)
    sc.save("intro")


TITLE = ("職闘", "プロフェッショナルズ")       # 上段（大）と下段


def make_title(big=None, small=None, name="title"):
    big, small = big or TITLE[0], small or TITLE[1]
    NAVY, W = (16, 16, 40), (248, 248, 248)
    red = (208, 32, 48)
    pals = [[NAVY, (4, 4, 14), (248, 216, 72), (72, 40, 104)]]
    pals += [[NAVY, W, c, red] for c in [(255, 244, 152), (255, 216, 64), (255, 160, 32), (240, 96, 24)]]
    pals += [[NAVY, W, (160, 216, 248), (40, 72, 184)], [NAVY, NAVY, NAVY, W]]
    sc = Scene(pals)
    # 上段: y 4〜47 に収める（下の段のパレットと混ざらないように）
    for size in range(44, 20, -1):
        m = logo_mask(big, size, gap=2)
        if m.shape[0] <= 37 and m.shape[1] <= 144:
            break
    h, w = m.shape
    stamp(sc, m, (160 - w) // 2 - 1, 6, 2, 1, 3)
    sc.region(0, 0, 20, 2, 1); sc.region(0, 2, 20, 1, 2); sc.region(0, 3, 20, 1, 3); sc.region(0, 4, 20, 2, 4)
    # 下段: y 50〜79
    for size in range(30, 7, -1):
        m2 = logo_mask(small, size, gap=1)
        if m2.shape[0] <= 22 and m2.shape[1] <= 144:
            break
    h2, w2 = m2.shape
    fill = np.where(np.arange(h2)[:, None] < h2 * 0.55, 1, 2) * np.ones((1, w2), np.uint8)
    stamp(sc, m2, (160 - w2) // 2 - 1, 53, fill.astype(np.uint8), 3, 3)
    sc.region(0, 6, 20, 6, 5)
    print(f"{name}: {big} {w}x{h}、{small} {w2}x{h2}")
    sc.region(0, 12, 20, 1, 6)
    sc.text("ＰＲＥＳＳ　ＳＴＡＲＴ", 36, 96, col=3)
    # 街（80px 周期でくり返して、タイルを節約する）
    sc.region(0, 13, 20, 5, 0)
    for y in range(116, 144):
        for x in range(160):
            if y >= 120 or (x + y) % 2 == 0:
                sc.idx[y, x] = 3
    for rep in (0, 80):
        for bx, bw, top in [(0, 14, 113), (14, 10, 106), (24, 18, 120), (42, 12, 109), (54, 10, 126), (64, 16, 116)]:
            sc.idx[top:144, rep + bx:rep + bx + bw] = 1
            for wy in range(top + 3, 142, 4):
                for wx in range(bx + 2, bx + bw - 2, 3):
                    if (wx * 7 + wy * 13) % 5 < 2:
                        sc.idx[wy:wy + 2, rep + wx] = 2
    sc.save(name)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    make_intro(); make_roster([("sales", "営業"), ("engineer", "エンジニア")], "roster")
    make_roster([("designer", "デザイナー"), ("accountant", "経理")], "roster2")
    make_roster([("legal", "法務")], "roster3", shadow=(fighter_cell("president")[0], "？？？")); make_title()
    print("scene art written to", OUT)
