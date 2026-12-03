"""オープニングとタイトルの曲を src/gen/music.c に書く。

16 分音符 1 つ = 6 フレーム（テンポ 150）。1 小節 16 ステップ。
  0〜79    前置き 5 小節（文の場面）: 低音の鼓動だけ
  80〜111  盛り上げ 2 小節（3 人の紹介）: 上がっていく旋律と太鼓
  112〜175 本編 4 小節（タイトル）: ここをくり返す。Em → C → D → B
同じ並びの後ろに、選択画面の曲とエンディングの曲を続けて置く（どこからどこまでをくり返すかは ROM が決める）。
  176〜239 選択画面 4 小節（16 分音符 = 7 フレーム）: 軽く跳ねる。G → Em → C → D
  240〜303 エンディング 夜の屋上 4 小節（8 フレーム）: 長い音だけ、太鼓なし。Em → C → G → D
  304〜367 エンディング 夜明け 4 小節（8 フレーム）: 上がっていく分散和音。C → D → Em → D
  368〜495 エンディング 走り出してから最後まで 8 小節（7 フレーム）: タイトルの旋律を長調にしたもの。G → D → Em → C → G → D → C → D
値は 0 = 前の音を伸ばす、1 = 止める、2 以上 = 音程表の番号。太鼓は 1 = バス、2 = スネア、3 = ハット。

対戦中の曲は別に src/gen/music_b1.c へ書く（バンク 0。対戦の本体のバンク 1 は残りが少ないため）。
16 分音符 1 つ = 5 フレーム（テンポ 180）、8 小節をくり返す。Em → Em → C → D → Em → G → A → B
効果音が矩形波 1 と雑音を使うので、旋律は矩形波 2、低音は波形メモリ、太鼓は雑音（効果音が鳴っている間は休む）。
"""
from pathlib import Path

GEN = Path(__file__).resolve().parents[1] / "src" / "gen"
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
table = [0, 0]


def note(n):
    midi = 12 * (int(n[-1]) + 1) + NAMES.index(n[:-1])
    reg = round(2048 - 131072 / (440 * 2 ** ((midi - 69) / 12)))
    if reg not in table:
        table.append(reg)
    return table.index(reg)


def bar(seq):
    out = []
    for n, length in seq:
        out += [1 if n == "-" else note(n)] + [0] * (length - 1)
    assert len(out) == 16, seq
    return out


def hits(n, steps):
    return [note(n) if i in steps else 0 for i in range(16)]


E8 = lambda n: [(n, 2)] * 6
lead = [1] + [0] * 79
lead += bar([("B4", 4), ("E5", 4), ("G5", 4), ("B5", 4)]) + bar([("E5", 4), ("G5", 4), ("B5", 4), ("E6", 4)])
lead += bar([("E5", 3), ("B4", 3), ("E5", 2), ("G5", 3), ("F#5", 3), ("E5", 2)])
lead += bar([("G5", 3), ("E5", 3), ("C5", 2), ("E5", 3), ("G5", 3), ("A5", 2)])
lead += bar([("A5", 3), ("F#5", 3), ("D5", 2), ("F#5", 3), ("A5", 3), ("B5", 2)])
lead += bar([("B5", 6), ("A5", 2), ("F#5", 4), ("D#5", 2), ("F#5", 2)])
bass = hits("E3", {0, 3}) * 2 + hits("E3", {0, 3, 8, 11}) * 2 + bar([("E3", 2)] * 8)
bass += bar([("E3", 2)] * 8) * 2
bass += bar(E8("E3") + [("G3", 2), ("A3", 2)]) + bar(E8("C3") + [("D3", 2), ("D3", 2)])
bass += bar(E8("D3") + [("B2", 2), ("B2", 2)]) + bar([("B2", 2)] * 6 + [("D#3", 2), ("F#3", 2)])
drum = [0] * 32 + ([1] + [0] * 15) * 3
drum += [1, 0, 0, 0, 2, 0, 0, 0, 1, 0, 0, 0, 2, 0, 0, 0] + [1, 0, 0, 0, 2, 0, 0, 0, 1, 0, 2, 0, 2, 2, 2, 2]
drum += [1, 0, 3, 0, 2, 0, 3, 0, 1, 0, 3, 1, 2, 0, 3, 0] * 3 + [1, 0, 3, 0, 2, 0, 3, 0, 1, 0, 3, 1, 2, 0, 2, 2]
assert len(lead) == len(bass) == len(drum) == 176

# ---- 選択画面 ----
B8 = lambda r, f: [(r, 4), (f, 2), (r, 2)] * 2
lead += bar([("G5", 2), ("B5", 2), ("D6", 2), ("B5", 1), ("-", 1), ("G5", 2), ("A5", 2), ("B5", 4)])
lead += bar([("E5", 2), ("G5", 2), ("B5", 2), ("G5", 1), ("-", 1), ("E5", 2), ("F#5", 2), ("G5", 4)])
lead += bar([("C5", 2), ("E5", 2), ("G5", 2), ("E5", 1), ("-", 1), ("C6", 3), ("B5", 3), ("A5", 2)])
lead += bar([("D5", 2), ("F#5", 2), ("A5", 2), ("F#5", 1), ("-", 1), ("D6", 2), ("C6", 2), ("A5", 2), ("F#5", 2)])
bass += bar(B8("G2", "D3")) + bar(B8("E2", "B2")) + bar(B8("C3", "G3")) + bar(B8("D3", "A3"))
drum += [1, 0, 3, 0, 3, 0, 3, 0, 1, 0, 3, 0, 2, 0, 3, 0] * 4
# ---- エンディング: 夜の屋上 ----
lead += bar([("B4", 6), ("E5", 6), ("G5", 4)]) + bar([("E5", 8), ("C5", 4), ("E5", 4)])
lead += bar([("D5", 6), ("B4", 6), ("G4", 4)]) + bar([("A4", 8), ("F#4", 4), ("A4", 4)])
bass += bar([("E3", 8), ("B2", 8)]) + bar([("C3", 8), ("G2", 8)]) + bar([("G2", 8), ("D3", 8)]) + bar([("D3", 8), ("A2", 8)])
drum += [0] * 64
# ---- エンディング: 夜明け ----
up = lambda a, b, c, d: bar([(a, 2), (b, 2), (c, 2), (d, 2), (c, 2), (b, 2), (c, 2), (d, 2)])
lead += up("C5", "E5", "G5", "C6") + up("D5", "F#5", "A5", "D6") + up("E5", "G5", "B5", "E6")
lead += bar([("D5", 4), ("F#5", 4), ("A5", 4), ("D6", 4)])
bass += bar([("C3", 2)] * 8) + bar([("D3", 2)] * 8) + bar([("E3", 2)] * 8) + bar([("D3", 2)] * 6 + [("E3", 2), ("F#3", 2)])
drum += [1, 0, 0, 0] * 8 + [1, 0, 0, 0, 2, 0, 0, 0] * 2 + [1, 0, 0, 0, 2, 0, 0, 0, 1, 0, 2, 0, 2, 2, 2, 2]
# ---- エンディング: 走り出してから最後まで ----
lead += bar([("G5", 3), ("D5", 3), ("G5", 2), ("B5", 3), ("A5", 3), ("G5", 2)])
lead += bar([("A5", 3), ("F#5", 3), ("D5", 2), ("F#5", 3), ("A5", 3), ("D6", 2)])
lead += bar([("B5", 3), ("G5", 3), ("E5", 2), ("G5", 3), ("B5", 3), ("E6", 2)])
lead += bar([("E6", 6), ("D6", 2), ("C6", 4), ("G5", 2), ("C6", 2)])
lead += bar([("D6", 3), ("B5", 3), ("G5", 2), ("B5", 3), ("D6", 3), ("G6", 2)])
lead += bar([("F#6", 3), ("D6", 3), ("A5", 2), ("D6", 3), ("F#6", 3), ("A5", 2)])
lead += bar([("C6", 3), ("E6", 3), ("G6", 2), ("E6", 3), ("C6", 3), ("E6", 2)])
lead += bar([("D6", 6), ("C6", 2), ("A5", 4), ("F#5", 2), ("A5", 2)])
bass += bar(E8("G2") + [("B2", 2), ("D3", 2)]) + bar(E8("D3") + [("A2", 2), ("D3", 2)])
bass += bar(E8("E3") + [("B2", 2), ("E3", 2)]) + bar(E8("C3") + [("E3", 2), ("G3", 2)])
bass += bar(E8("G2") + [("B2", 2), ("D3", 2)]) + bar(E8("D3") + [("A2", 2), ("D3", 2)])
bass += bar(E8("C3") + [("E3", 2), ("G3", 2)]) + bar([("D3", 2)] * 6 + [("F#3", 2), ("A3", 2)])
drum += [1, 0, 3, 0, 2, 0, 3, 0, 1, 0, 3, 1, 2, 0, 3, 0] * 7 + [1, 0, 3, 0, 2, 0, 3, 0, 1, 0, 3, 1, 2, 0, 2, 2]
assert len(lead) == len(bass) == len(drum) == 496 and len(table) < 256

arr = lambda name, v, t="uint8_t": f"const {t} {name}[] = {{{','.join(map(str, v))}}};\n"
GEN.mkdir(parents=True, exist_ok=True)
(GEN / "music.c").write_text('/* tools/make_music.py が生成。手で編集しない。 */\n#pragma bank 2\n#include <stdint.h>\n'
                             + arr("mus_freq", table, "uint16_t") + arr("mus_lead", lead) + arr("mus_bass", bass) + arr("mus_drum", drum))
(GEN / "music.h").write_text("""/* tools/make_music.py が生成。手で編集しない。 */
#ifndef MUSIC_H
#define MUSIC_H
#include <stdint.h>
#define MUS_SPEED 6
#define MUS_ROSTER 80
#define MUS_LOOP 112
#define MUS_END 176
#define MUS_SEL 176       /* 選択画面 */
#define MUS_SEL_END 240
#define MUS_EA 240        /* エンディング: 夜の屋上 */
#define MUS_EB 304        /* エンディング: 夜明け */
#define MUS_EC 368        /* エンディング: 走り出してから最後まで */
#define MUS_EEND 496
extern const uint16_t mus_freq[];
extern const uint8_t mus_lead[], mus_bass[], mus_drum[];
#endif
""")

# ---------------- 対戦中の曲 ----------------
table_b = [0, 0]


def note_b(n):
    global table
    keep, table = table, table_b
    try:
        return note(n)
    finally:
        table = keep


def bar_b(seq):
    out = []
    for n, length in seq:
        out += [1 if n == "-" else note_b(n)] + [0] * (length - 1)
    assert len(out) == 16, seq
    return out


def drive(root, fifth, octave):          # 8 分で刻む低音: 根音 根音 オクターブ 根音 / 5 度 根音 オクターブ 5 度
    return bar_b([(root, 2), (root, 2), (octave, 2), (root, 2), (fifth, 2), (root, 2), (octave, 2), (fifth, 2)])


bl = bar_b([("E5", 2), ("-", 1), ("E5", 1), ("G5", 2), ("E5", 2), ("B5", 3), ("A5", 3), ("G5", 2)])
bl += bar_b([("E5", 2), ("-", 1), ("E5", 1), ("G5", 2), ("A5", 2), ("G5", 2), ("E5", 2), ("D5", 2), ("E5", 2)])
bl += bar_b([("C5", 2), ("-", 1), ("C5", 1), ("E5", 2), ("G5", 2), ("C6", 3), ("B5", 3), ("G5", 2)])
bl += bar_b([("D5", 2), ("-", 1), ("D5", 1), ("F#5", 2), ("A5", 2), ("D6", 4), ("A5", 2), ("F#5", 2)])
bl += bar_b([("E6", 3), ("D6", 3), ("B5", 2), ("G5", 3), ("A5", 3), ("B5", 2)])
bl += bar_b([("D6", 3), ("B5", 3), ("G5", 2), ("B5", 3), ("D6", 3), ("G6", 2)])
bl += bar_b([("E6", 3), ("C#6", 3), ("A5", 2), ("C#6", 3), ("E6", 3), ("A5", 2)])
bl += bar_b([("B5", 4), ("F#5", 2), ("B5", 2), ("D#6", 2), ("F#6", 2), ("B5", 1), ("-", 1), ("B5", 2)])
bb = drive("E2", "B2", "E3") * 2 + drive("C2", "G2", "C3") + drive("D2", "A2", "D3")
bb += drive("E2", "B2", "E3") + drive("G2", "D3", "G3") + drive("A2", "E3", "A3")
bb += bar_b([("B2", 2)] * 4 + [("B2", 2), ("D#3", 2), ("F#3", 2), ("B3", 2)])
bd = ([1, 0, 3, 0, 2, 0, 3, 3, 1, 0, 3, 1, 2, 0, 3, 0] * 3 + [1, 0, 3, 0, 2, 0, 3, 3, 1, 0, 1, 0, 2, 2, 2, 2]) * 2
assert len(bl) == len(bb) == len(bd) == 128
# 波形メモリの低音（丸みのあるのこぎり波）。4 ビット × 32 個を 16 バイトに詰める
wave = [15, 15, 14, 14, 13, 12, 12, 11, 10, 10, 9, 8, 8, 7, 6, 6, 5, 4, 4, 3, 2, 2, 1, 0, 0, 1, 3, 5, 8, 11, 13, 14]
wave_bytes = [wave[i] << 4 | wave[i + 1] for i in range(0, 32, 2)]
(GEN / "music_b1.c").write_text('/* tools/make_music.py が生成。手で編集しない。 */\n#include <stdint.h>\n'
                                + arr("bt_freq", table_b, "uint16_t") + arr("bt_lead", bl) + arr("bt_bass", bb)
                                + arr("bt_drum", bd) + arr("bt_wave", wave_bytes))
h = (GEN / "music.h").read_text().replace("#endif\n", """#define BT_SPEED 5
#define BT_LEN 128
extern const uint16_t bt_freq[];
extern const uint8_t bt_lead[], bt_bass[], bt_drum[], bt_wave[];
#endif
""")
(GEN / "music.h").write_text(h)
