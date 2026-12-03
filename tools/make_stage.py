"""ステージ「退勤後の屋上」と HUD を、8x8 タイルの組み合わせで描く。

絵を縮小して作らない。タイル（8x8、1 パレット 4 色）を先に定義し、それを並べて
画面を組む。出力は art/stage/rooftop.png（256x144）、hud.png（160x16）、
bars.png（72x8）、palettes.json。人が Aseprite で描き直すときも同じ形式で置けば
tools/convert.py がそのまま読む。
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "art" / "stage"

# ---- パレット（各色は 8 の倍数。GBC の 5bit 階調にそのまま落ちる） ----
INDIGO, PURPLE, ROSE, ORANGE = (40, 32, 88), (96, 56, 128), (192, 88, 120), (248, 160, 104)
NAVY, BLD, LIT, DIM = (24, 24, 56), (56, 48, 104), (248, 216, 120), (120, 96, 128)
FL_D, FL_M, FL_L, FL_H = (40, 40, 72), (88, 80, 120), (136, 128, 160), (200, 192, 208)
W_D, W_M, W_L, W_H = (24, 24, 56), (72, 88, 112), (128, 152, 160), (232, 232, 208)
PALE, WHITE = (248, 216, 136), (248, 248, 216)
V_RED, V_WHT = (208, 56, 72), (240, 240, 232)
H_BG, H_WHT, H_YEL, H_RED = (16, 16, 40), (248, 248, 240), (248, 208, 64), (224, 64, 72)

PALETTES = {
    "sky": [INDIGO, PURPLE, ROSE, ORANGE],
    "building": [NAVY, BLD, LIT, DIM],
    "vending": [NAVY, V_RED, V_WHT, LIT],
    "floor": [FL_D, FL_M, FL_L, FL_H],
    "wall": [W_D, W_M, W_L, W_H],
    "sun": [ROSE, ORANGE, PALE, WHITE],
    "hud": [H_BG, H_WHT, H_YEL, H_RED],
    "roofline": [NAVY, BLD, ROSE, LIT],
}


def tile(rows, pal):
    """8 行の文字列（0-3）からタイルを作る。"""
    assert len(rows) == 8 and all(len(r) == 8 for r in rows), rows
    return np.array([[pal[int(c)] for c in r] for r in rows], dtype=np.uint8)


def solid(color):
    return np.tile(np.array(color, dtype=np.uint8), (8, 8, 1))


def dither(a, b, level):
    """level 0-4。行ごとに密度を変える横縞ディザ（空の色の境目用）。"""
    t = np.zeros((8, 8, 3), dtype=np.uint8)
    for y in range(8):
        for x in range(8):
            if level == 1:
                on = (y % 4 == 3) and ((x + y // 4 * 2) % 4 == 0)
            elif level == 2:
                on = (y % 2 == 1) and ((x + (y // 2) * 2) % 4 == 0)
            elif level == 3:
                on = (x + y) % 2 == 0 and y % 2 == 1 or (y % 4 == 2 and x % 4 == 1)
            else:
                on = False
            t[y, x] = b if on else a
    return t


# ---- 遠景のビル（palette: building  0=NAVY 1=BLD 2=LIT 3=DIM） ----
B = PALETTES["building"]
def bld(l, r):
    """窓 2 つ。l, r は 2=点灯 3=消灯。"""
    w = lambda v: str(v) * 2
    row = "1" + w(l) + "11" + w(r) + "0"
    return tile(["11111110", row, row, row, "11111110", "11111110", "11111110", "11111110"], B)
BLD_TILES = [bld(3, 3), bld(2, 3), bld(3, 2), bld(2, 2)]
BLD_ROOF = [tile(["00000000", "01111110"] + ["1" + str(a) * 2 + "11" + str(b) * 2 + "0"] * 3 +
                 ["11111110"] * 3, B) for a, b in [(3, 3), (2, 3), (3, 2)]]
BLD_PLAIN = tile(["11111110"] * 8, B)

# 屋上の突起（palette: roofline  0=NAVY 1=BLD 2=ROSE 3=LIT）
R = PALETTES["roofline"]
ANTENNA = tile(["22202222", "22202222", "22000222", "22202222", "22202222", "22202222", "20000022", "20111102"], R)
TANK = tile(["22222222", "22000022", "20111102", "20111102", "20111102", "22000022", "22022022", "22022022"], R)
BEACON = tile(["22232222", "22202222", "22202222", "22202222", "22202222", "22000222", "22010222", "22010222"], R)

# ---- 手前の壁と床 ----
W = PALETTES["wall"]
WALL_TOP = tile(["33333333", "22222222", "22222222", "11111111", "11111111", "11111111", "11111111", "11111111"], W)
WALL_TOP_SEAM = tile(["33333303", "22222202", "22222202", "11111101", "11111111", "11111111", "11111111", "11111111"], W)
WALL = tile(["11111111"] * 8, W)
WALL_STAIN = tile(["11111111", "11101111", "11101111", "11001111", "11011111", "11111111", "11111111", "11111111"], W)
WALL_BASE = tile(["11111111", "11111111", "11111111", "11111111", "11111111", "00000000", "00000000", "00000000"], W)
WALL_VENT = tile(["11111111", "10000001", "10222201", "10000001", "10222201", "10000001", "11111111", "11111111"], W)

# 室外機 2x2（wall）
AC = [tile(r, W) for r in (
    ["00000000", "03333333", "03222222", "03200000", "03202222", "03202000", "03202022", "03202022"],
    ["00000000", "33333330", "22222210", "00000210", "22220210", "00020210", "20020210", "20020210"],
    ["03202000", "03202222", "03200000", "03222222", "03222222", "01111111", "00100000", "00100000"],
    ["00020210", "22220210", "00000210", "22222210", "22232210", "11111110", "00000100", "00000100"],
)]

# 階段室 4x5 を塗り分ける部品（wall）
HUT_ROOF_L = tile(["00000000", "03333333", "03222222", "00000000", "01111111", "01222222", "01222222", "01222222"], W)
HUT_ROOF = tile(["00000000", "33333333", "22222222", "00000000", "11111111", "22222222", "22222222", "22222222"], W)
HUT_ROOF_R = tile(["00000000", "33333330", "22222210", "00000000", "11111110", "22222210", "22222210", "22222210"], W)
HUT_L = tile(["01222222"] * 8, W)
HUT = tile(["22222222"] * 8, W)
HUT_R = tile(["22222210"] * 8, W)
DOOR_TL = tile(["22222222", "20000000", "20111111", "20111111", "20113333", "20113000", "20113033", "20113033"], W)
DOOR_TR = tile(["22222222", "00000002", "11111102", "11111102", "33331102", "00031102", "33031102", "33031102"], W)
DOOR_L = tile(["20113333", "20111111", "20111111", "20111111", "20111111", "20111111", "20111111", "20111111"], W)
DOOR_R = tile(["33331102", "11111102", "11111102", "11131102", "11131102", "11111102", "11111102", "11111102"], W)
LAMP = tile(["22222222", "22200222", "22033022", "22033022", "22200222", "22222222", "22222222", "22222222"], W)

# 自動販売機 2x3（vending  0=NAVY 1=RED 2=WHITE 3=LIT）
V = PALETTES["vending"]
VEND = [tile(r, V) for r in (
    ["00000000", "01111111", "01222222", "01233232", "01233232", "01222222", "01232332", "01232332"],
    ["00000000", "11111110", "22222210", "32332210", "32332210", "22222210", "33232210", "33232210"],
    ["01222222", "01111111", "01313131", "01111111", "01111111", "01100000", "01103333", "01100000"],
    ["22222210", "11111110", "31313110", "11111110", "11111110", "00011110", "33011310", "00011110"],
    ["01111111", "01111111", "01000000", "01022222", "01000000", "01111111", "00000000", "00100000"],
    ["11111110", "11111110", "00000010", "22222010", "00000010", "11111110", "00000000", "00000100"],
)]

# 床（floor  0=暗 1=中 2=明 3=ハイライト）
F = PALETTES["floor"]
FLOOR_EDGE = tile(["33333333", "22222222", "22222222", "22222222", "22222222", "22222222", "22222222", "11111111"], F)
FLOOR_EDGE_SEAM = tile(["33333313", "22222212", "22222212", "22222212", "22222212", "22222212", "22222212", "11111111"], F)
FLOOR_MID = tile(["11111111"] * 7 + ["00000000"], F)
FLOOR_MID_SEAM = tile(["11011111"] * 7 + ["00000000"], F)
FLOOR_MID_CRACK = tile(["11111111", "11111011", "11110111", "11110111", "11101111", "11111111", "11111111", "00000000"], F)
FLOOR_LOW = tile(["11111111", "10101010", "01010101", "00000000", "00000000", "00000000", "00000000", "00000000"], F)
FLOOR_DRAIN = tile(["11111111", "11000011", "10010101", "10101001", "10010101", "11000011", "11111111", "00000000"], F)


def build():
    cols, rows = 32, 18
    grid = [[None] * cols for _ in range(rows)]
    sky = PALETTES["sky"]
    bands = [solid(INDIGO)] * 3 + [dither(INDIGO, PURPLE, 2), solid(PURPLE), dither(PURPLE, ROSE, 2),
                                    solid(ROSE), solid(ROSE), dither(ROSE, ORANGE, 2)] + [solid(ORANGE)] * 3
    for y in range(12):
        for x in range(cols):
            grid[y][x] = bands[y]
    # 雲（空の帯の中に 1 段階明るい色の筋を置く。同じ 3 枚を使い回す）
    cloud_p = [tile(["00000000"] * 3 + ["00000111", "01111111", "00111111", "00000000", "00000000"], [PURPLE, ROSE, 0, 0][:2] + [ROSE, ROSE]),
               tile(["00000000"] * 3 + ["11111111", "11111111", "11111111", "01111110", "00000000"], [PURPLE, ROSE, ROSE, ROSE]),
               tile(["00000000"] * 3 + ["11100000", "11111110", "11111000", "00000000", "00000000"], [PURPLE, ROSE, ROSE, ROSE])]
    cloud_i = [tile(["00000000"] * 2 + ["00000011", "00111111", "00011111"] + ["00000000"] * 3, [INDIGO, PURPLE, PURPLE, PURPLE]),
               tile(["00000000"] * 2 + ["11111100", "11111111", "11110000"] + ["00000000"] * 3, [INDIGO, PURPLE, PURPLE, PURPLE])]
    for x0 in (2, 13, 24):
        for i, t in enumerate(cloud_p):
            grid[4][x0 + i] = t
    for x0 in (8, 19, 28):
        for i, t in enumerate(cloud_i):
            grid[2][x0 + i] = t

    img = np.zeros((rows * 8, cols * 8, 3), dtype=np.uint8)

    def paint():
        for y in range(rows):
            for x in range(cols):
                if grid[y][x] is not None:
                    img[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = grid[y][x]
    paint()

    # 夕日（sun パレットの 4 色だけで、空の ROSE/ORANGE の帯の上に描く）
    cx, cy, rad = 148, 86, 21
    for y in range(56, 96):
        for x in range(cx - rad - 1, cx + rad + 2):
            d = (x - cx) ** 2 + (y - cy) ** 2
            if d <= rad * rad:
                stripe = y >= 78 and (y - 78) % 5 >= 3   # 下半分に横縞の切れ目
                if stripe:
                    continue
                img[y, x] = WHITE if d <= (rad - 7) ** 2 and y < 80 else PALE
    for y in range(7, 12):
        for x in range(cols):
            grid[y][x] = img[y * 8:y * 8 + 8, x * 8:x * 8 + 8].copy()

    # 遠景のビル（幅と屋上はタイル境界にそろえる）
    rng = np.random.default_rng(7)
    for x0, w, top in [(0, 3, 8), (3, 2, 10), (5, 4, 7), (9, 2, 9), (11, 3, 10), (14, 2, 8), (21, 3, 9),
                       (24, 2, 7), (26, 4, 10), (30, 2, 8)]:
        for x in range(x0, x0 + w):
            grid[top][x] = BLD_ROOF[rng.integers(0, 3)]
            for y in range(top + 1, 12):
                grid[y][x] = BLD_TILES[rng.choice(4, p=[0.45, 0.2, 0.2, 0.15])] if y < 11 else BLD_PLAIN
    for x, y, t in [(1, 7, ANTENNA), (6, 6, TANK), (8, 6, BEACON), (24, 6, ANTENNA), (15, 7, TANK), (31, 7, BEACON)]:
        grid[y][x] = t

    # 手前の壁
    for x in range(cols):
        grid[12][x] = WALL_TOP_SEAM if x % 4 == 3 else WALL_TOP
        grid[13][x] = WALL_STAIN if x in (6, 17, 29) else (WALL_VENT if x in (10, 20) else WALL)
        grid[14][x] = WALL_BASE
    # 室外機
    for x0 in (2, 14):
        grid[13][x0], grid[13][x0 + 1], grid[14][x0], grid[14][x0 + 1] = AC
    # 自動販売機
    x0 = 8
    for i in range(3):
        grid[12 + i][x0], grid[12 + i][x0 + 1] = VEND[i * 2], VEND[i * 2 + 1]
    # 階段室（右寄り）
    x0 = 24
    for dx, t in enumerate([HUT_ROOF_L, HUT_ROOF, HUT_ROOF, HUT_ROOF, HUT_ROOF_R]):
        grid[9][x0 + dx] = t
    for y in range(10, 15):
        for dx, t in enumerate([HUT_L, HUT, HUT, HUT, HUT_R]):
            grid[y][x0 + dx] = t
    grid[11][x0 + 1] = LAMP
    grid[12][x0 + 2], grid[12][x0 + 3] = DOOR_TL, DOOR_TR
    for y in (13, 14):
        grid[y][x0 + 2], grid[y][x0 + 3] = DOOR_L, DOOR_R
    # 床
    for x in range(cols):
        grid[15][x] = FLOOR_EDGE_SEAM if x % 4 == 1 else FLOOR_EDGE
        grid[16][x] = FLOOR_MID_SEAM if x % 4 == 3 else FLOOR_MID
        grid[17][x] = FLOOR_LOW
    for x in (5, 22):
        grid[16][x] = FLOOR_MID_CRACK
    grid[16][12] = FLOOR_DRAIN
    grid[16][27] = FLOOR_DRAIN
    paint()
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img).save(OUT / "rooftop.png")


# ---- HUD ----
def bdf_glyphs(path, chars):
    want = {ord(c) for c in chars}
    out, code, rows, in_bm = {}, None, [], False
    for line in Path(path).read_text(encoding="latin-1").splitlines():
        if line.startswith("ENCODING"):
            code = int(line.split()[1])
        elif line == "BITMAP":
            in_bm, rows = True, []
        elif line == "ENDCHAR":
            if code in want:
                rows = (rows + [0] * 8)[:8]     # 7 行で定義された字を 8 行にそろえる
                out[chr(code)] = [[(v >> (7 - b)) & 1 for b in range(8)] for v in rows]
            in_bm = False
        elif in_bm:
            rows.append(int(line[:2], 16))
    return out


def build_hud():
    names = {"sales": "営業", "engineer": "エンジニア", "designer": "デザイナー", "accountant": "経理", "legal": "法務", "president": "社長", "ai": "ＡＩ"}      # 5 文字まで。ai は最後の相手
    g = bdf_glyphs(ROOT / "art/fonts/misaki_gothic_2nd.bdf", "".join(names.values()) + "ＫＯ")
    img = np.zeros((16, 160, 3), dtype=np.uint8)
    img[:] = H_BG

    def text(s, x, y, color):
        for ch in s:
            for yy, row in enumerate(g[ch]):
                for xx, on in enumerate(row):
                    if on:
                        img[y + yy, x + xx] = color
            x += 8
    text("ＫＯ", 72, 0, H_YEL)
    Image.fromarray(img).save(OUT / "hud.png")
    for kind, s in names.items():           # 名前は 1 人ずつ 40x8 の札にして、対戦ごとに貼り替える
        img = np.zeros((8, 40, 3), dtype=np.uint8)
        img[:] = H_BG
        text(s, 0, 0, H_WHT)
        Image.fromarray(img).save(OUT / f"name-{kind}.png")

    # 体力バー。左から n px（0-8）が残量。行 0 と 7 は枠、空きは赤。
    bars = np.zeros((8, 72, 3), dtype=np.uint8)
    for n in range(9):
        for y in range(8):
            for x in range(8):
                if y in (0, 7):
                    c = H_BG
                elif y in (1, 6):
                    c = H_WHT
                else:
                    c = H_YEL if x < n else H_RED
                bars[y, n * 8 + x] = c
    Image.fromarray(bars).save(OUT / "bars.png")


if __name__ == "__main__":
    build()
    build_hud()
    hx = lambda v: ["%02x%02x%02x" % tuple(c) for c in v]
    (OUT / "rooftop.json").write_text(json.dumps({k: hx(v) for k, v in PALETTES.items() if k != "hud"}, indent=1))
    (OUT / "hud.json").write_text(json.dumps({"hud": hx(PALETTES["hud"])}, indent=1))
    print("stage art written to", OUT)
