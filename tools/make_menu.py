"""選択画面とエンディングの絵を作る。make_scenes.py と同じく 1 枚 160x144、パレット 7 本まで。

1 枚絵のほかに、場面の途中で差し替える「貼り替え用の絵」を作る。貼り替え用の絵は決まった枠（タイル数）の絵を
縦に並べた PNG で、ROM では選ばれた 1 つぶんだけを VRAM の 2 枚目へ送る。
  portraits   : 5 人の立ち姿（対戦用の絵を 2 倍）。80x64 を 5 段。服と髪でパレットを 2 本使う
  select-info : 選択画面の名前・特徴・強さの目安。80x72 を 6 段
  select-sp   : 選択画面の必殺技の名前。112x16 を 6 段
  select-face6: 6 枚目の顔のパネル（「？」と社長）。24x24 を 2 段
  talk-line   : 最後の相手の前の会話。144x32 を 8 段
  ending-line : エンディングで 1 人ずつに添える文 2 行。144x32 を 6 段（最後は社長）
  ending-head : エンディングの見出し。144x24 を 3 段（最後は空。見出しを消すときに使う）

  select : 0 地、1 見出し、2 選ばれていない項目、3 服、4 髪、5 説明、6 選ばれている項目
  ending : 0 空と街、1 見出し、2 文、3 服、4 髪
  dawn   : 0 空と屋上だけ。5 人は ROM が対戦用の絵を背景に描き、朝日は OBJ（sun.png、64x64）で出す
  end    : 最後の 1 枚絵（朝焼け、朝日、5 人の影、「おつかれさまでした」）
選ばれている項目は、帯の色（パレット 6 は地の色が明るい）と矢印の両方で示す。矢印は全部の行に描いてある。パレット 2 の矢印の色（3 番目）は、
ROM が地の色に書き換えて隠す（絵の上では見えるように、暗い色で塗っておく）。
行送りは目安の 16〜18 より詰めて 12 にしている（6 人を並べるため。字を 10px に下げて、字の上下に 1px ずつ空けた）。

書体: 難易度は美咲フォント（8px）。選択画面の名前は PixelMplus10（10px）、説明とエンディングの文は PixelMplus12（12px）。
どちらも art/fonts に同梱（M+ FONT LICENSE）。
見出しは Noto Sans JP の Black と Bold（SIL Open Font License。~/Library/Fonts か build/fonts に置く。リポジトリには入れていない）。
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import make_stage
from make_scenes import Scene, fighter_cell, headline, logo_mask, BOLD_FONT, FONT, OUT, ROOT

PEOPLE = [("sales", "営業", "標準型。鞄のリーチ", "飛び込み営業", ("営業がいなければ、", "仕事は生まれない。")),
          ("engineer", "エンジニア", "遅いが一撃が重い", "強制再起動", ("エンジニアがいなければ、", "何も動かない。")),
          ("designer", "デザイナー", "最速。蹴りが長い", "全ボツ", ("デザイナーがいなければ、", "誰にも伝わらない。")),
          ("accountant", "経理", "離れて伝票を投げる", "経費精算", ("経理がいなければ、", "会社は続かない。")),
          ("legal", "法務", "構えて受け、打ち返す", "差し止め", ("法務がいなければ、", "誰も守れない。"))]
# クリアすると選べるようになる人。一覧・立ち姿・説明に入る。エンディングでは、自分が社長のときだけ最初に 1 人で出る（走る 5 人には入らない）
HIDDEN = [("president", "社長", "つかんで離さない", "上場", ("社長がいなければ、", "誰も決められない。"))]
LEVELS = [("やさしい", 5), ("ふつう", 10), ("むずかしい", 14)]      # 難易度の項目と、その帯の左端の列（帯は字の左右に 4px ずつ）
HEADS = ["ＡＩは止まった", "明日も、ともに働く", "", "最終査定"]       # 3 つ目は空（見出しを消すときに使う）。4 つ目は社長との会話
# 最後の相手の前の会話（夜の屋上）。社長 → 自分 → 社長。1 行は 12 字まで。scene.c は 0、1 + 自分の番号、7 の順に出す
TALK = [("よくここまで来た。", "最後は、私が査定する。"),
        ("社長でも、", "手は抜きませんよ。"), ("……動作確認、", "させてもらいます。"), ("その査定、", "全ボツにしてあげる。"),
        ("では、きっちり", "精算いたします。"), ("異議は、ここで", "申し立てます。"), ("私が、もう一人……？", "どちらが本物か、決める。"),
        ("君の仕事は、すべて", "学習させてもらった。")]
BG = (40, 36, 88)
W = (248, 248, 248)
PW, PH = 10, 8                  # 立ち姿の枠（タイル）
TW, TH = 18, 4                  # 文の枠（タイル）。12px の字を 2 行（字は下へ 2px はみ出すことがあるので、行の間をあける）
HW, HH = 18, 3                  # 見出しの枠
BODY_FONT = ROOT / "art/fonts/PixelMplus12-Regular.ttf"
SMALL_FONT = ROOT / "art/fonts/PixelMplus10-Regular.ttf"      # 選択画面の一覧（10px）
HEAD_FONT = next((p for p in (Path.home() / "Library/Fonts/NotoSansJP-Black.otf", ROOT / "build/fonts/NotoSansJP-Black.otf")
                  if p.exists()), None)


def ttf_mask(s, font, size, thr=128):
    """アウトラインの書体を、白黒の字面にする。上下左右の余白は切り落とす。"""
    f = ImageFont.truetype(str(font), size)
    im = Image.new("L", (size * len(s) + 16, size * 2), 0)
    ImageDraw.Draw(im).text((4, 4), s, font=f, fill=255)
    a = np.array(im) > thr
    ys, xs = np.where(a)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def head_mask(s, max_w, max_h):
    """見出し。枠に収まるいちばん大きい字で組む。"""
    assert HEAD_FONT, "見出しの書体 NotoSansJP-Black.otf が ~/Library/Fonts にも build/fonts にもない"
    for size in range(22, 9, -1):
        m = ttf_mask(s, HEAD_FONT, size, 110)
        if m.shape[0] <= max_h and m.shape[1] <= max_w:
            return m
    raise AssertionError(s)


def put(a, m, x, y, col=3, shadow=None):
    h, w = m.shape
    if shadow is not None:
        v = a[y + 1:y + 1 + h, x + 1:x + 1 + w]
        v[m[:v.shape[0], :v.shape[1]]] = shadow
    a[y:y + h, x:x + w][m] = col


def draw_text(a, s, x, y, scale=1, col=3, shadow=None):
    g = make_stage.bdf_glyphs(FONT, s)
    for i, ch in enumerate(s):
        if ch == "　":
            continue
        m = np.kron(np.array(g[ch], np.uint8), np.ones((scale, scale), np.uint8)).astype(bool)
        h, w = m.shape
        X = x + i * 8 * scale
        if shadow is not None:
            v = a[y + 1:y + 1 + h, X + 1:X + 1 + w]
            v[m[:v.shape[0], :v.shape[1]]] = shadow
        a[y:y + h, X:X + w][m] = col


def save_strip(name, rows, pal):
    """文の貼り替え用の絵。rows は (高さ 16, 幅 144) の色番号の配列。"""
    idx = np.concatenate(rows)
    Image.fromarray(np.array(pal, np.uint8)[idx]).save(OUT / f"{name}.png")
    (OUT / f"{name}.json").write_text(json.dumps({"palette": ["%02x%02x%02x" % c for c in pal], "count": len(rows)}))


def two_lines(lines, center=False, y0=2, size=12, pitch=14):
    """12px（size が 10 なら 10px）の字で 2 行。center なら 2 行をまとめて中央に置く（左端はそろえる）。"""
    a = np.zeros((TH * 8, TW * 8), np.uint8)
    f = ImageFont.truetype(str(BODY_FONT if size == 12 else SMALL_FONT), size)
    im = Image.new("L", (TW * 8 * 2, TH * 8), 0)
    d = ImageDraw.Draw(im)
    for k, s in enumerate(lines):
        d.text((0, y0 + k * pitch), s, font=f, fill=255)
    m = np.array(im) > 128
    xs = np.where(m.any(0))[0]
    assert xs.max() < TW * 8, lines
    x0 = (TW * 8 - xs.max()) // 2 if center else 0
    a[:, x0:][m[:, :TW * 8 - x0]] = 3
    return a


class Canvas:
    """headline() に渡すための、色番号だけの面。"""
    def __init__(self, w, h):
        self.idx = np.zeros((h, w), np.uint8)


def big_line(s):
    """見出し 1 つ。オープニングと同じ作り（太字の斜体、縁取り、上下 2 色の塗り）。"""
    c = Canvas(HW * 8 + 16, HH * 8 + 8)
    if s:
        headline(c, s, 4, HW * 8 + 8, HH * 8)
    return c.idx[4:4 + HH * 8, 8:8 + HW * 8]


def make_portraits():
    """5 人の立ち姿。枠の下端中央にそろえる。8x8 ごとに服（0）か髪（1）のパレットを選ぶ。"""
    rows, pals, attrs, mixed = [], [], [], 0
    for key, label, *_ in PEOPLE + HIDDEN:
        a, pal = fighter_cell(key)
        ys, xs = np.where(a > 0)
        big = np.kron(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], np.ones((2, 2), np.uint8))
        h, w = big.shape
        assert h <= PH * 8 and w <= PW * 8, (label, w, h)
        idx = np.zeros((PH * 8, PW * 8), np.uint8)
        X = (PW * 8 - w) // 2
        idx[PH * 8 - h:, X:X + w] = big
        at = np.zeros((PH, PW), np.uint8)
        for ty in range(PH):
            for tx in range(PW):
                t = idx[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                if (t == 4).any():              # 髪の色は別パレット。同じタイルに服の色もあれば、少ないほうを輪郭色にする
                    if (t == 2).any():
                        t[t == (4 if (t == 4).sum() <= (t == 2).sum() else 2)] = 1
                        mixed += 1
                    if (t == 4).any():
                        at[ty, tx] = 1
                        t[t == 4] = 2
        body = [BG] + pal[:3]
        hair = [BG, pal[0], pal[3], pal[2]] if len(pal) > 3 else body
        rgb = np.zeros((PH * 8, PW * 8, 3), np.uint8)
        for ty in range(PH):
            for tx in range(PW):
                p = np.array(hair if at[ty, tx] else body, np.uint8)
                rgb[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = p[idx[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]]
        rows.append(rgb); attrs.append(at.tolist())
        pals.append([["%02x%02x%02x" % c for c in body], ["%02x%02x%02x" % c for c in hair]])
    Image.fromarray(np.concatenate(rows)).save(OUT / "portraits.png")
    (OUT / "portraits.json").write_text(json.dumps({"palettes": pals, "attr": attrs, "count": len(rows)}))
    print("portraits: 髪と服が同じタイルに入って輪郭色に落とした数", mixed)


def arrow(sc, x, y, col=2):
    for k in range(4):                           # 右向きの三角（7x7 の字面に合わせる）
        sc.idx[y + k:y + 7 - k, x + 1 + k] = col


def body_mask(s, size=12):
    """12px（または 10px）の字 1 行。上下の余白は切らない（字の上端は 1 行目あたり）。"""
    f = ImageFont.truetype(str(BODY_FONT if size == 12 else SMALL_FONT), size)
    im = Image.new("L", (size * len(s) + 4, size + 4), 0)
    ImageDraw.Draw(im).text((0, 0), s, font=f, fill=255)
    return np.array(im) > 128


# ---------------- 選択画面（顔のパネル） ----------------
# 上から: 見出し（16px）、立ち姿（左）と名前・特徴・強さの目安（右）、必殺技の名前、6 人の顔のパネル、難易度。
# 背景パレットは 8 本を使い切る:
#   0 字と目安（地、うすい紫、黄、白）  1・2 立ち姿の服と髪（ROM が選んだ人の色に書き換える。地は台の色）
#   3〜7 顔のパネル（営業、エンジニア、デザイナーと法務、経理、社長）。顔は 1 人 4 色（地、輪郭、色、肌）
# 選んでいる顔の枠と、難易度の矢印は OBJ（cursor.png）で出す。背景のパレットに空きがないため。
PANEL, DIMC, YEL = (56, 52, 120), (136, 128, 200), (248, 216, 72)
SEL_PORTRAIT = (0, 2)            # 立ち姿の枠の左上（タイル）。80x64
SEL_INFO = (10, 2, 10, 9)        # 名前・特徴・強さの目安の枠（タイル）
SEL_SP = (1, 11, 14, 2)          # 必殺技の名前の枠
FACE_Y, FACE_X = 13, 1           # 顔のパネル: 上端の行と左端の列（タイル）。1 枚 3x3 タイル、6 枚を隙間なく並べる
LEVEL_X = [18, 70, 108]          # 難易度の字の左端（px）。scene.c の矢印の位置と合わせる
LEVEL_Y = 131
# 特徴の 2 行と、強さの目安（速さ、重さ、間合い。1〜5）。目安は歩く速さ・強攻撃の重さ・技の届く距離から付けた
INFO = {"sales": (("標準型。", "鞄のリーチ"), (4, 3, 4)), "engineer": (("遅いが", "一撃が重い"), (2, 5, 2)),
        "designer": (("最速。", "蹴りが長い"), (5, 2, 4)), "accountant": (("離れて", "伝票を投げる"), (2, 2, 5)),
        "legal": (("構えて受け、", "打ち返す"), (1, 4, 3)), "president": (("つかんで", "離さない"), (3, 4, 2))}
BROWN = [PANEL, (56, 34, 44), (168, 104, 60), (252, 228, 200)]      # デザイナーと法務の顔で共有する（髪の茶色）


def face_palettes():
    """顔のパネルのパレット 5 本と、人ごとの (パレット番号, 色番号の読み替え)。"""
    cells = {k: fighter_cell(k) for k, *_ in PEOPLE + HIDDEN}
    def body(k):
        return [PANEL] + cells[k][1][:3]
    acc = cells["accountant"][1]
    pals = [body("sales"), body("engineer"), BROWN, [PANEL, acc[0], acc[3], acc[2]], body("president")]
    use = {"sales": (3, {1: 1, 2: 2, 3: 3}), "engineer": (4, {1: 1, 2: 2, 3: 3}),
           "designer": (5, {1: 1, 2: 1, 3: 3, 4: 2}), "legal": (5, {1: 1, 2: 1, 3: 3, 4: 2}),
           "accountant": (6, {1: 1, 2: 1, 3: 3, 4: 2}), "president": (7, {1: 1, 2: 2, 3: 3, 4: 1})}
    return pals, use, cells


def face_panel(a, remap):
    """対戦用の立ち姿から、頭を中心に 22x22 を切り出して 24x24 のパネルにする（外周 1px は輪郭色）。"""
    ys, xs = np.where(a > 0)
    top = ys.min()
    hx = np.where((a[top:top + 13] > 0).any(0))[0]
    cx = (hx.min() + hx.max() + 1) // 2
    x0, y0 = max(0, min(32 - 22, cx - 11)), max(0, top - 2)
    crop = a[y0:y0 + 22, x0:x0 + 22]
    out = np.zeros((24, 24), np.uint8)
    out[0, :] = out[-1, :] = out[:, 0] = out[:, -1] = 1
    for src, dst in remap.items():
        out[1:23, 1:23][crop == src] = dst
    return out


def make_cursor():
    """選択画面の OBJ: 顔のパネルに重ねる 24x24 の枠（8x16 の枠 3 列 × 2 段）と、難易度の矢印。fighters と同じ 32x32 の 1 コマ。"""
    a = np.zeros((32, 32), np.uint8)
    a[0:24, 0:24] = 2
    a[2:22, 2:22] = 0
    a[0, 0] = a[0, 23] = a[23, 0] = a[23, 23] = 0                   # 角を 1px 落とす
    for k in range(4):                                              # 右向きの三角（4 列目の上の枠）
        a[4 + k:11 - k, 25 + k] = 2
    pal = [(16, 16, 40), YEL, W]
    rgba = np.zeros((32, 32, 4), np.uint8)
    for i, c in enumerate(pal, 1):
        rgba[a == i] = c + (255,)
    Image.fromarray(rgba, "RGBA").save(ROOT / "art/fighters/cursor.png")
    (ROOT / "art/fighters/cursor.json").write_text(json.dumps({"palette": ["%02x%02x%02x" % c for c in pal]}))


def text10(a, s, x, y, col):
    m = body_mask(s, 10)
    put(a, m[:a.shape[0] - y, :a.shape[1] - x], x, y, col)


def make_select(extra=()):
    fpals, use, cells = face_palettes()
    text = [BG, DIMC, YEL, W]
    pals = [text, [PANEL] * 4, [PANEL] * 4] + fpals
    sc = Scene(pals)
    # 見出し
    put(sc.idx, body_mask("だれで出勤する？")[:14], 4, 1, 2)
    sc.idx[14, 4:156] = 1
    # 立ち姿の台
    sc.idx[80:84, 8:72] = 1
    # 顔のパネル。6 枚目（社長）は貼り替える絵（解放前は「？」）
    people = PEOPLE + HIDDEN
    for i, (key, *_ ) in enumerate(people[:len(PEOPLE)]):
        pn, remap = use[key]
        tx = FACE_X + i * 3
        sc.region(tx, FACE_Y, 3, 3, pn)
        sc.idx[FACE_Y * 8:FACE_Y * 8 + 24, tx * 8:tx * 8 + 24] = face_panel(cells[key][0], remap)
    # 難易度
    for label, x in zip(("やさしい", "ふつう", "むずかしい"), LEVEL_X):
        text10(sc.idx, label, x, LEVEL_Y, 3)
    if extra:
        return sc
    sc.save("select")
    d = json.loads((OUT / "select.json").read_text())
    d["patches"] = [{"group": "portrait", "x": SEL_PORTRAIT[0], "y": SEL_PORTRAIT[1], "pal": 1},
                    {"group": "info", "x": SEL_INFO[0], "y": SEL_INFO[1], "pal": 0},
                    {"group": "sp", "x": SEL_SP[0], "y": SEL_SP[1], "pal": 0},
                    {"group": "face6", "x": FACE_X + 15, "y": FACE_Y, "pal": 0}]
    (OUT / "select.json").write_text(json.dumps(d))
    # 名前・特徴・強さの目安（80x72 を人数ぶん）
    rows = []
    for key, label, _, sp, _ in people:
        a = np.zeros((SEL_INFO[3] * 8, SEL_INFO[2] * 8), np.uint8)
        put(a, body_mask(label)[:14], 0, 1, 3)
        a[15, 0:76] = 1
        lines, st = INFO[key]
        for k, t in enumerate(lines):
            text10(a, t, 0, 17 + k * 11, 3)
        for k, (lab, v) in enumerate(zip(("速さ", "重さ", "間合い"), st)):
            y = 40 + k * 10
            text10(a, lab, 0, y, 1)
            for n in range(5):
                a[y + 3:y + 8, 34 + n * 7:34 + n * 7 + 5] = 2 if n < v else 1
        rows.append(a)
    save_grid("select-info", rows, text)
    # 必殺技の名前（112x16 を人数ぶん）
    rows = []
    for key, label, _, sp, _ in people:
        a = np.zeros((SEL_SP[3] * 8, SEL_SP[2] * 8), np.uint8)
        text10(a, f"必殺「{sp}」", 0, 3, 2)
        rows.append(a)
    save_grid("select-sp", rows, text)
    # 6 枚目のパネル: 0 段目が「？」、1 段目が社長の顔。色は段ごとに違う（0 は字のパレット、1 は社長のパレット）
    q = np.zeros((24, 24), np.uint8)
    q[0, :] = q[-1, :] = q[:, 0] = q[:, -1] = 1
    put(q, body_mask("？")[:14], 6, 5, 1)
    pn, remap = use["president"]
    f = face_panel(cells["president"][0], remap)
    rgb = np.concatenate([np.array(text, np.uint8)[q], np.array(fpals[pn - 3], np.uint8)[f]])
    Image.fromarray(rgb).save(OUT / "select-face6.png")
    hexes = lambda pp: ["%02x%02x%02x" % c for c in pp]
    (OUT / "select-face6.json").write_text(json.dumps({"palettes": [[hexes(text)], [hexes(fpals[pn - 3])]],
                                                        "attr": [[[0] * 3] * 3] * 2, "count": 2}))
    make_cursor()


def save_grid(name, rows, pal):
    """貼り替える絵（色番号の配列を縦に並べる）。"""
    Image.fromarray(np.array(pal, np.uint8)[np.concatenate(rows)]).save(OUT / f"{name}.png")
    (OUT / f"{name}.json").write_text(json.dumps({"palette": ["%02x%02x%02x" % c for c in pal], "count": len(rows)}))


NAVY = (16, 16, 40)
NIGHT = [(24, 24, 64), (4, 4, 14), (248, 216, 72), (56, 48, 112)]
TEXT = [NAVY, (4, 4, 14), (248, 216, 72), W]


def city(sc, base, tops):
    for rep in (0, 80):                              # 街（80px 周期。タイトルと同じ作り）
        for bx, bw, top in tops:
            sc.idx[top:base, rep + bx:rep + bx + bw] = 1
            for wy in range(top + 3, base - 2, 4):
                for wx in range(bx + 2, bx + bw - 2, 3):
                    if (wx * 7 + wy * 13) % 5 < 2:
                        sc.idx[wy:wy + 2, rep + wx] = 2


def make_ending():
    """夜の屋上。上は空、足元に街並み、下は文を出す暗い帯。立ち姿と文を貼り替えて、戦ってきた人を順に見せる。"""
    pals = [NIGHT, [NIGHT[0], (24, 40, 136), (144, 184, 248), W], TEXT, [BG] * 4, [BG] * 4]
    sc = Scene(pals)
    sc.region(0, 0, 20, 3, 1)
    sc.region(0, 14, 20, 4, 2)
    for y in range(92, 96):                          # 地平線の明るみ
        for x in range(160):
            if y >= 94 or (x + y) % 2 == 0:
                sc.idx[y, x] = 3
    sc.idx[96:112] = 3
    sc.idx[88:91, 32:128] = 1                        # 立ち姿が乗る屋上の縁
    city(sc, 112, [(0, 14, 101), (14, 10, 97), (24, 18, 105), (42, 12, 99), (54, 10, 107), (64, 16, 102)])
    sc.save("ending")
    d = json.loads((OUT / "ending.json").read_text())
    d["patches"] = [{"group": "head", "x": 1, "y": 0, "pal": 1}, {"group": "portrait", "x": 5, "y": 3, "pal": 3},
                    {"group": "line", "x": 1, "y": 14, "pal": 2}]
    (OUT / "ending.json").write_text(json.dumps(d))
    save_strip("ending-line", [two_lines(q, True) for *_, q in PEOPLE + HIDDEN], TEXT)
    save_strip("talk-line", [two_lines(q, True) for q in TALK], TEXT)
    save_strip("ending-head", [big_line(s) for s in HEADS], pals[1])


def lerp(a, b, t):
    return tuple(int(round(a[k] + (b[k] - a[k]) * t)) for k in range(3))


def ramp(stops, n):
    """色の並び stops を n 段に引き伸ばす。"""
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(stops) - 1)
        k = min(int(t), len(stops) - 2)
        out.append(lerp(stops[k], stops[k + 1], t - k))
    return out


def make_dawn():
    """夜明けの屋上。絵は空と屋上だけで、横に動いても変わらないように模様を入れない。
    5 人は ROM が対戦用の絵を背景に描く（影から色つきになり、走って画面の外へ出る）。朝日は OBJ で屋上の後ろから昇る。
    空は 12 段の色を、ROM が走査線に合わせて塗り替える（1 段目は見出しの後ろの 24px、次の 10 段は 4px ずつ、最後は 5 人の後ろ）。
    夜の 12 色から朝の 12 色へ移す。"""
    sc = Scene([NIGHT])
    sc.idx[96:144] = 1                               # 屋上。足元は y 96
    sc.save("dawn")
    d = json.loads((OUT / "dawn.json").read_text())
    d["patches"] = [{"group": "head", "x": 1, "y": 0, "pal": 7}]
    hexs = lambda cs: ["%02x%02x%02x" % c for c in cs]
    d["night"] = hexs(ramp([(8, 8, 32), (24, 20, 64), (56, 40, 104)], 12))
    d["day"] = hexs(ramp([(32, 56, 152), (88, 112, 208), (176, 136, 200), (248, 160, 136), (255, 200, 120)], 12))
    sun = [(255, 252, 224), (255, 224, 96), (255, 128, 48)]
    d["sun"] = hexs(sun)
    (OUT / "dawn.json").write_text(json.dumps(d))
    Image.fromarray(sun_disc(64, sun)).save(OUT / "sun.png")


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def sun_disc(size, cols):
    """朝日: 芯・中・縁の 3 色。色の境目は網点で混ぜて、にじんで見えるようにする。"""
    im = np.zeros((size, size, 4), np.uint8)
    R = size / 2 - 0.5
    for y in range(size):
        for x in range(size):
            r = np.hypot(x - R, y - R) / R
            if r > 1:
                continue
            t = r * 3.2 - 0.9 + (BAYER[y & 3, x & 3] - 0.5) * 0.9      # 0 未満は芯、1 までは中、その外は縁
            im[y, x] = cols[0 if t < 0.5 else (1 if t < 1.5 else 2)] + (255,)
    return im


def make_end():
    """最後の 1 枚絵。朝焼けの空、屋上の向こうに昇る朝日、その前に 5 人の小さな影、「おつかれさまでした」。
    色を自由に塗ってから、8x8 ごとに収まるパレットを 7 本の中から選ぶ（収まらないタイルがあれば止める）。"""
    A, B, C, G = (32, 48, 136), (112, 104, 192), (240, 136, 120), (255, 200, 120)
    O, M, CC = (255, 136, 48), (255, 224, 96), (255, 252, 224)
    DARK, WIN, OUTL, HI, LO = (24, 20, 48), (255, 232, 144), (16, 12, 40), (255, 244, 152), (255, 152, 32)
    pals = [[A, OUTL, LO, HI], [A, B, C, G], [C, O, M, DARK], [C, G, O, M], [G, O, M, CC], [G, DARK, WIN, W], [DARK, O, M, CC]]
    img = np.zeros((144, 160, 3), np.uint8)
    for y in range(144):                             # 空: 色の境目の 8px は網点で混ぜる
        for x in range(160):
            th = BAYER[y & 3, x & 3]
            if y < 48: c = A
            elif y < 56: c = B if (y - 48) / 8 > th else A
            elif y < 64: c = C if (y - 56) / 8 > th else B
            elif y < 88: c = C
            elif y < 96: c = G if (y - 88) / 8 > th else C
            else: c = G
            img[y, x] = c
    for y, x0, x1 in ((70, 8, 32), (78, 128, 152)):      # 朝日に照らされた雲の筋（朝日から離して置く）
        img[y:y + 2, x0:x1] = G
    for x, y in ((11, 27), (27, 43), (3, 43), (139, 35), (155, 27), (123, 43)):      # タイルの中の同じ位置に置く（同じタイルを使い回せる）           # 残った星
        img[y, x] = HI
    cx, cy, R = 80, 122, 62                          # 朝日は屋上の縁から半分のぞく。5 人の影が全部入る大きさ
    for y in range(64, 112):
        for x in range(160):
            r = np.hypot(x - cx, y - cy)
            if r <= R:
                t = r / R * 3.2 - 0.9 + (BAYER[y & 3, x & 3] - 0.5) * 0.5
                img[y, x] = CC if t < 0.5 else (M if t < 1.5 else O)
    img[112:] = DARK                                 # 屋上と、両脇の街並み
    for bx, bw, top in [(0, 8, 98), (8, 8, 104), (144, 6, 105), (150, 10, 99)]:      # 空の色が混ざる段（y 88〜95）には掛けない
        img[top:112, bx:bx + bw] = DARK
        for wy in range(top + 3, 110, 4):
            for wx in range(bx + 2, bx + bw - 2, 3):
                if (wx * 7 + wy * 13) % 5 < 2:
                    img[wy:wy + 2, wx] = WIN
    for i, (key, *_) in enumerate(PEOPLE):          # 5 人の影（歩きのコマ。体だけ）。全員が朝日の円の中に入るように並べる
        d = json.loads((ROOT / "art/fighters" / f"{key}.json").read_text())
        a, _ = fighter_cell(key, d["anims"]["walk"]["frames"][i % 4][0])
        ys, xs = np.where(a[:, 8:26] > 0)
        m = a[ys.min():ys.max() + 1, 8 + xs.min():8 + xs.max() + 1] > 0
        h, w = m.shape
        X = 80 + (i - 2) * 16 - w // 2
        img[112 - h:112, X:X + w][m] = DARK
    c = Canvas(176, 64)                              # 見出しは 2 行。空の上のほう（色が平らなところ）に置く
    headline(c, "おつかれさま", 4, 150, 24)
    headline(c, "でした", 26, 150, 24)
    lg = c.idx[2:50, 0:160]
    img[0:48][lg > 0] = np.array([A, OUTL, LO, HI], np.uint8)[lg[lg > 0]]
    for s_, y, col, size in (("職闘 プロフェッショナルズ", 119, W, 11), ("ＴＨＥ　ＥＮＤ", 133, WIN, 9)):      # 屋上の暗いところに、作品名
        m = logo_mask(s_, size, shear=0.0, gap=1, font=BOLD_FONT)
        X = (160 - m.shape[1]) // 2
        img[y:y + m.shape[0], X:X + m.shape[1]][m] = col
    sc = Scene(pals)                                 # 8x8 ごとにパレットを選ぶ
    bad = 0
    for ty in range(18):
        for tx in range(20):
            t = img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            cols = {tuple(int(v) for v in px) for px in t.reshape(-1, 3)}
            fit = [k for k, p in enumerate(pals) if cols <= set(p)]
            if not fit:
                bad += 1
                print(f"end: タイル ({tx},{ty}) の色がどのパレットにも収まらない", sorted(cols))
                continue
            p = pals[fit[0]]
            sc.attr[ty, tx] = fit[0]
            sc.idx[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = [[p.index(tuple(int(v) for v in px)) for px in row] for row in t]
    assert not bad
    sc.save("end")


if __name__ == "__main__":
    make_portraits(); make_select(); make_ending(); make_dawn(); make_end()
    print("menu art written to", OUT)
