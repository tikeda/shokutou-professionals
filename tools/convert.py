"""art/ の PNG と JSON を検査して、src/gen/ の C ソースに変換する。

絵が GBC の枠に収まっているかを、変換の時点で数えて止める（記録ではなく実測）。
  背景: 8x8 タイルごとに 1 パレット 4 色、固有タイル数の上限
  OBJ : 1 枚 3 色＋透明、コマは 32x32、同じ走査線に並ぶ OBJ 数
結果は build/art-report.txt にも書く。
"""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ART, GEN, BUILD = ROOT / "art", ROOT / "src" / "gen", ROOT / "build"
BG_TILE_BUDGET = 192          # BG 用 VRAM 256 枚のうち、文字や演出用に 64 枚を残す
OBJ_LINE_LIMIT = 10
ANIMS = ["idle", "walk", "jump_up", "jump_fall", "jump_atk", "light", "heavy", "guard", "hit", "down", "lie", "win", "special"]
ATTACKS = ["light", "heavy", "jump_atk", "special"]
report, errors = [], []


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb555(c):
    return (c[2] >> 3) << 10 | (c[1] >> 3) << 5 | (c[0] >> 3)


def tile2bpp(idx):
    out = bytearray()
    for row in idx:
        lo = hi = 0
        for v in row:
            lo = lo << 1 | (int(v) & 1)
            hi = hi << 1 | (int(v) >> 1)
        out += bytes((lo, hi))
    return bytes(out)


def carr(name, data, typ="uint8_t"):
    body = ",".join(str(v) for v in data)
    return f"const {typ} {name}[] = {{{body}}};\n"


# ---------------- 背景 ----------------
def bg_tiles_of(path, pals, names, label):
    """画像を 8x8 に切り、(パレット番号, 2bpp) の列を返す。収まらないタイルは場所を報告。"""
    img = np.array(Image.open(path).convert("RGB"))
    h, w = img.shape[:2]
    assert h % 8 == 0 and w % 8 == 0, f"{path}: 8 の倍数の寸法が必要"
    out = []
    for ty in range(h // 8):
        for tx in range(w // 8):
            t = img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            cols = {tuple(c) for c in t.reshape(-1, 3)}
            fit = [i for i, p in enumerate(pals) if cols <= set(p)]
            if not fit:
                errors.append(f"{label}: タイル ({tx},{ty}) の {len(cols)} 色がどのパレットにも収まらない "
                              f"{sorted('%02x%02x%02x' % c for c in cols)}")
                out.append((0, bytes(16)))
                continue
            p = pals[fit[0]]
            idx = np.array([[p.index(tuple(c)) for c in row] for row in t])
            out.append((fit[0], tile2bpp(idx)))
    return out, w // 8, h // 8


STAGES = ["rooftop", "office", "station"]
SCENES = ["intro", "roster", "roster2", "roster3", "title", "select", "ending", "dawn", "end"]        # 1 枚絵（160x144）。順番は scene.c と合わせる
ROSTER_PAGES = 3
SCENE_BANKS = {"roster3": 11, "select": 11, "ending": 11, "dawn": 11, "end": 11}      # 書いていない絵は SCENE_BANK（8）。8 はほぼ埋まっている
# 場面の途中で貼り替える絵: 名前 → (ファイル, VRAM の 2 枚目での置き場所, 幅, 高さ（タイル）)。同じ置き場所の絵は同じ枠に入れ替わる
PATCHES = {"portrait": ("portraits", 0, 10, 8), "info": ("select-info", 80, 10, 9), "sp": ("select-sp", 170, 14, 2),
           "face6": ("select-face6", 198, 3, 3), "line": ("ending-line", 80, 18, 4), "talk": ("talk-line", 80, 18, 4), "head": ("ending-head", 160, 18, 3)}
PATCH_BANKS = {"portrait": 9, "info": 10, "sp": 10, "face6": 9, "line": 9, "talk": 13, "head": 10}
FIGHTERS = ["sales", "engineer", "designer", "accountant", "legal", "president"]
BASE_COUNT = 5                   # 最初から選べる人数。その後ろは隠しキャラ（社長）
FIGHTER_BANKS = [3, 4, 5, 6, 7, 12]      # キャラの絵は 1 人 1 バンク。8〜11 は 1 枚絵と貼り替える絵
SCENE_BANK = 8
NAME_LEN = 5


def convert_bg():
    """共有タイル（体力バー・HUD）を先頭に固定し、その後ろに各ステージのタイルを載せ替える。"""
    hud_pal = [hexrgb(c) for c in json.loads((ART / "stage/hud.json").read_text())["hud"]]
    shared, index = [], {}
    bars, _, _ = bg_tiles_of(ART / "stage/bars.png", [hud_pal], None, "bars")
    for _, d in bars:              # 体力バーは 0-8 番に固定（重複していても詰めない）
        shared.append(d)
    hud, _, _ = bg_tiles_of(ART / "stage/hud.png", [hud_pal], None, "hud")
    hud_map = []
    for _, d in hud:
        if d not in index:
            index[d] = len(shared); shared.append(d)
        hud_map.append(index[d])
    blank = bytes(16)                # 名前札（1 人 5 タイル）。1P は左寄せ、2P は右寄せ
    if blank not in index:
        index[blank] = len(shared); shared.append(blank)
    names = []
    for k in FIGHTERS + ["ai"]:
        nt, _, _ = bg_tiles_of(ART / f"stage/name-{k}.png", [hud_pal], None, f"name-{k}")
        ids = []
        for _, d in nt:
            if d not in index:
                index[d] = len(shared); shared.append(d)
            ids.append(index[d])
        n = max([i + 1 for i, v in enumerate(ids) if v != index[blank]] or [0])
        names.append((ids, [index[blank]] * (NAME_LEN - n) + ids[:n]))
    base = len(shared)
    src = "#pragma bank 2\n#include \"assets.h\"\n"
    src += carr("shared_tiles", b"".join(shared)) + carr("hud_map", hud_map)
    rows = []
    for si, name in enumerate(STAGES):
        pj = json.loads((ART / f"stage/{name}.json").read_text())
        if len(pj) > 7:
            errors.append(f"{name}: 背景パレットは 7 本まで（8 本目は HUD 用）。{len(pj)} 本ある")
        pals = [[hexrgb(c) for c in v] for v in pj.values()][:7]
        st, sw, sh = bg_tiles_of(ART / f"stage/{name}.png", pals, None, name)
        tiles, tix, smap = [], {}, []
        for _, d in st:
            if d not in tix:
                tix[d] = len(tiles); tiles.append(d)
            smap.append(base + tix[d])
        report.append(f"背景 {name}: {sw}x{sh} = {sw * sh} マス、固有タイル {len(tiles)} 枚（使い回し率 "
                      f"{100 - 100 * len(tiles) // (sw * sh)}%）、共有 {base} 枚と合わせて {base + len(tiles)} / 上限 {BG_TILE_BUDGET}")
        if base + len(tiles) > BG_TILE_BUDGET:
            errors.append(f"{name}: 背景タイルが上限を超えた: {base + len(tiles)} > {BG_TILE_BUDGET}")
        if (sw, sh) != (32, 18):
            errors.append(f"{name}: ステージは 256x144 で描く")
        pal555 = [rgb555(c) for q in pals for c in q] + [0] * (28 - 4 * len(pals)) + [rgb555(c) for c in hud_pal]
        src += carr(f"st{si}_tiles", b"".join(tiles)) + carr(f"st{si}_map", smap)
        src += carr(f"st{si}_attr", [q for q, _ in st]) + carr(f"st{si}_pal", pal555, "uint16_t")
        rows.append(f"{{st{si}_tiles,{len(tiles)},st{si}_map,st{si}_attr,st{si}_pal}}")
    src += "const stage_t stages[] = {" + ",".join(rows) + "};\n"
    return src, base, names


def convert_scenes(base):
    """1 枚絵。タイルごとのパレットは JSON の attr で決まっている。共有タイルの後ろに載せ替える。"""
    files, rows, decl, banks = {}, [], "", []
    for si, name in enumerate(SCENES):
        d = json.loads((ART / f"scenes/{name}.json").read_text())
        pals = [[hexrgb(c) for c in p] for p in d["palettes"]]
        if len(pals) > 8:
            errors.append(f"{name}: パレットは 8 本まで。{len(pals)} 本ある")
        img = np.array(Image.open(ART / f"scenes/{name}.png").convert("RGB"))
        if img.shape[:2] != (144, 160):
            errors.append(f"{name}: 1 枚絵は 160x144 で描く")
            continue
        tiles, tix, smap, at = [], {}, [], []
        for ty in range(18):
            for tx in range(20):
                a = d["attr"][ty][tx]
                p, t = pals[a], img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                cols = {tuple(c) for c in t.reshape(-1, 3)}
                if not cols <= set(p):
                    errors.append(f"{name}: タイル ({tx},{ty}) にパレット {a} にない色がある "
                                  f"{sorted('%02x%02x%02x' % c for c in cols - set(p))}")
                    dd = bytes(16)
                else:
                    dd = tile2bpp(np.array([[p.index(tuple(c)) for c in row] for row in t]))
                if dd not in tix:
                    tix[dd] = len(tiles); tiles.append(dd)
                smap.append(base + tix[dd]); at.append(a)
        for pt in d.get("patches", []):              # 貼り替える枠: タイル番号を VRAM の 2 枚目の置き場所に向ける
            _, slot, pw, ph = PATCHES[pt["group"]]
            for k in range(pw * ph):
                c = (pt["y"] + k // pw) * 20 + pt["x"] + k % pw
                smap[c] = slot + k; at[c] = pt["pal"] | 8
        report.append(f"1 枚絵 {name}: 固有タイル {len(tiles)} 枚、共有 {base} 枚と合わせて {base + len(tiles)} / 上限 256、パレット {len(pals)} 本")
        if base + len(tiles) > 256:
            errors.append(f"{name}: タイルが上限を超えた: {base + len(tiles)} > 256")
        pal555 = [rgb555(c) for q in pals for c in q] + [0] * (32 - 4 * len(pals))
        bank = SCENE_BANKS.get(name, SCENE_BANK)
        src = files.setdefault(bank, f'#pragma bank {bank}\n#include "assets.h"\n')
        src += carr(f"sc{si}_tiles", b"".join(tiles)) + carr(f"sc{si}_map", smap)
        src += carr(f"sc{si}_attr", at) + carr(f"sc{si}_pal", pal555[:32], "uint16_t")
        files[bank] = src
        decl += f"extern const uint8_t sc{si}_tiles[], sc{si}_map[], sc{si}_attr[];\nextern const uint16_t sc{si}_pal[];\n"
        rows.append(f"{{sc{si}_tiles,{len(tiles) & 255},sc{si}_map,sc{si}_attr,sc{si}_pal}}")
        banks.append(bank)
    # 一覧はバンク 0 に置く（絵は場面ごとのバンク）
    return files, decl + "const stage_t scenes[] = {" + ",".join(rows) + "};\n" + carr("scene_banks", banks)


def convert_patches():
    """貼り替える絵。立ち姿は 8x8 ごとのパレット（服 0・髪 1）と色を、文は絵だけを持つ。"""
    files = {b: f'#pragma bank {b}\n#include "assets.h"\n' for b in sorted(set(PATCH_BANKS.values()) | {10})}
    rows, decl = [], ""
    for gi, (g, (fname, slot, pw, ph)) in enumerate(PATCHES.items()):
        d = json.loads((ART / f"scenes/{fname}.json").read_text())
        img = np.array(Image.open(ART / f"scenes/{fname}.png").convert("RGB"))
        n, bank = d["count"], PATCH_BANKS[g]
        if img.shape[:2] != (ph * 8 * n, pw * 8):
            errors.append(f"{fname}: {pw * 8}x{ph * 8} を {n} 段で描く")
            continue
        data, attr, pal = bytearray(), [], []
        for v in range(n):
            if "palettes" in d:
                pp = [[hexrgb(c) for c in q] for q in d["palettes"][v]]
                pal += [rgb555(c) for q in pp for c in q]
            for k in range(pw * ph):
                tx, ty = k % pw, v * ph + k // pw
                a = d["attr"][v][k // pw][tx] if "attr" in d else 0
                p = pp[a] if "palettes" in d else [hexrgb(c) for c in d["palette"]]
                t = img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                cols = {tuple(c) for c in t.reshape(-1, 3)}
                if not cols <= set(p):
                    errors.append(f"{fname}: {v} 段目のタイル ({tx},{k // pw}) にパレットにない色がある")
                    data += bytes(16)
                else:
                    data += tile2bpp(np.array([[p.index(tuple(c)) for c in row] for row in t]))
                attr.append(a)
        files[bank] += carr(f"pt{gi}_tiles", data)
        decl += f"extern const uint8_t pt{gi}_tiles[];\n"
        at = pl = "0"
        if "attr" in d:
            files[bank] += carr(f"pt{gi}_attr", attr) + carr(f"pt{gi}_pal", pal, "uint16_t")
            decl += f"extern const uint8_t pt{gi}_attr[];\nextern const uint16_t pt{gi}_pal[];\n"
            at, pl = f"pt{gi}_attr", f"pt{gi}_pal"
        rows.append(f"{{pt{gi}_tiles,{at},{pl},{bank},{slot},{pw},{ph}}}")
        report.append(f"貼り替える絵 {fname}: {n} 段 × {pw * ph} 枚（{len(data)} バイト、バンク {bank}）、置き場所 {slot}〜{slot + pw * ph - 1} / 256")
    # 夜明け: 空の色の行き先（パレット 0 と 1）と、昇る朝日（OBJ。64x64 を 8x16 の枠 32 個で）
    dj = json.loads((ART / "scenes/dawn.json").read_text())
    b0 = decl + "const patch_t patches[] = {" + ",".join(rows) + "};\n"
    b0 += carr("sky_night", [rgb555(hexrgb(c)) for c in dj["night"]], "uint16_t")
    b0 += carr("sky_day", [rgb555(hexrgb(c)) for c in dj["day"]], "uint16_t")
    sun_pal = [hexrgb(c) for c in dj["sun"]]
    sun = sheet_cells(ART / "scenes/sun.png", sun_pal, 64, "sun")[0]
    files[10] += carr("sun_tiles", obj_bytes(sun)[0])
    b0 += carr("sun_pal", [0] + [rgb555(c) for c in sun_pal], "uint16_t")
    return files, b0


# ---------------- OBJ ----------------
def sheet_cells(path, pal, size, label):
    img = np.array(Image.open(path).convert("RGBA"))
    cells = []
    for y in range(0, img.shape[0], size):
        for x in range(0, img.shape[1], size):
            c = img[y:y + size, x:x + size]
            idx = np.zeros((size, size), np.uint8)
            for yy in range(size):
                for xx in range(size):
                    r, g, b, a = c[yy, xx]
                    if a < 128:
                        continue
                    if (r, g, b) not in pal:
                        errors.append(f"{label}: コマ {len(cells)} の ({xx},{yy}) がパレット外の色 "
                                      f"{r:02x}{g:02x}{b:02x}（OBJ は 3 色＋透明）")
                        continue
                    idx[yy, xx] = pal.index((r, g, b)) + 1
            cells.append(idx)
    while cells and not cells[-1].any():
        cells.pop()
    return cells


def obj_bytes(idx):
    """8x16 の OBJ 順（行→列、各 OBJ は上・下の 2 タイル）に並べる。mask は中身のある OBJ。"""
    h, w = idx.shape
    data, mask, n = bytearray(), 0, 0
    for r in range(h // 16):
        for c in range(w // 8):
            blk = idx[r * 16:r * 16 + 16, c * 8:c * 8 + 8]
            if blk.any():
                mask |= 1 << n
            data += tile2bpp(blk[:8]) + tile2bpp(blk[8:])
            n += 1
    return bytes(data), mask


def convert_fighter(i, name, names):
    d = json.loads((ART / f"fighters/{name}.json").read_text())
    pal = [hexrgb(c) for c in d["palette"]]
    hair = hexrgb(d["hair"]) if "hair" in d else None       # 髪の色: 服の色（2 色目）と入れ替えた 2 本目のパレット
    smear = hexrgb(d["smear"]) if "smear" in d else None  # 振りの軌跡の色。体とは別の OBJ に分け、火花のパレットの黄色で出す
    cells = sheet_cells(ART / f"fighters/{name}.png", pal + [hair or (1, 2, 3)] + ([smear] if smear else []), 32, name)
    data, masks, tops, line_max = bytearray(), [], [], 0
    extra, sm_cell, sm_mask, sm_line = [], [], [], 0
    for ci, idx in enumerate(cells):
        top = 0
        layer = np.where(idx == 5, 2, 0).astype(np.uint8)
        idx[idx == 5] = 0
        for k in range(8):                                  # 8x16 の枠ごとに、髪のパレットを使うかを決める
            blk = idx[(k // 4) * 16:(k // 4) * 16 + 16, (k % 4) * 8:(k % 4) * 8 + 8]
            if (blk == 4).any():
                if (blk == 2).any():
                    errors.append(f"{name}: コマ {ci} の枠 {k}（8x16）に髪の色と服の色が両方ある。1 枠は 1 パレット")
                top |= 1 << k
                blk[blk == 4] = 2
        tops.append(top)
        b, m = obj_bytes(idx)
        data += b
        masks.append(m)
        line_max = max(line_max, bin(m & 0x0F).count("1"), bin(m >> 4).count("1"))
        sb, sm = obj_bytes(layer)
        if sm:
            if bin(sm).count("1") > 4:
                errors.append(f"{name}: コマ {ci} の軌跡が 8x16 の枠 4 つに収まらない（{bin(sm).count('1')} 枠）")
            sm_cell.append(len(cells) + len(extra)); extra.append(sb)
            sm_line = max(sm_line, bin(m & 0x0F).count("1") + bin(sm & 0x0F).count("1"),
                          bin(m >> 4).count("1") + bin(sm >> 4).count("1"))
        else:
            sm_cell.append(255)
        sm_mask.append(sm)
    for sb in extra:
        data += sb
    frames, anims = [], []
    for a in ANIMS:
        an = d["anims"][a]
        anims.append((len(frames), len(an["frames"]), int(bool(an.get("loop")))))
        for cell, dur in an["frames"]:
            if cell >= len(cells):
                errors.append(f"{name}: anim {a} がコマ {cell} を指すが、絵は {len(cells)} コマ")
            frames.append((cell, dur))

    def boxes(table, default=None):
        out = []
        for c in range(len(cells)):
            b = table.get(str(c), default)
            if b is None:
                out.append((0, 0, 0, 0))
                continue
            x, y, w, h = b
            if x < 0 or y < 0 or x + w > 32 or y + h > 32:
                errors.append(f"{name}: コマ {c} の判定 {b} が 32x32 の外")
            out.append((x, y, w, h))
        return out
    hurt = boxes(d["hurt"], d["hurt"].get("default"))
    hit = boxes(d["hit"])
    st, p = d["stats"], f"f{i}_"
    b1 = carr(p + "frames", [f"{{{c},{t}}}" for c, t in frames], "frame_t")
    b1 += carr(p + "anims", [f"{{{s},{n},{l}}}" for s, n, l in anims], "anim_t")
    b1 += carr(p + "hurt", ["{%d,%d,%d,%d}" % b for b in hurt], "box_t")
    b1 += carr(p + "hit", ["{%d,%d,%d,%d}" % b for b in hit], "box_t")
    b1 += carr(p + "mask", masks) + carr(p + "top", tops) + carr(p + "smear", sm_cell) + carr(p + "smask", sm_mask)
    b1 += carr(p + "attacks", ["{%d,%d,%d,%d,%d,%d,%d,%d}" % tuple(d["attacks"][a].get(k, 0) for k in
               ("damage", "hitstop", "hitstun", "blockstun", "push", "shake", "down", "chip")) for a in ATTACKS], "attack_t")
    sp = d["special"]                # 必殺技の動き: from〜to コマ目の間だけ前へ進み、from コマ目で跳ぶ。着地で land コマ目へ
    if not 1 <= sp["from"] <= sp["to"] < len(d["anims"]["special"]["frames"]):
        errors.append(f"{name}: special の from/to がコマ数の外")
    spc = "{%d,%d,%d,%d,%d,%d,%d,%d}" % tuple(sp.get(k, 0) for k in ("from", "to", "land", "vx", "vy", "rehit", "shot", "counter"))
    stats = "{%d,%d,%d,%d,%d,%d}" % tuple(st[k] for k in ("hp", "walk_f", "walk_b", "jump_vy", "jump_vx", "gravity"))
    pal2 = [pal[0], hair, pal[2]] if hair else pal
    p555 = ",".join(str(v) for q in (pal, pal2) for v in [0] + [rgb555(c) for c in q])
    nl, nr = ("{" + ",".join(map(str, v)) + "}" for v in names[i])
    entry = f"{{{p}frames,{p}anims,{p}hurt,{p}hit,{p}mask,{p}top,{p}smear,{p}smask,{p}attacks,{stats},{spc},{p}cells,{FIGHTER_BANKS[i]},{{{p555}}},{nl},{nr}}}"
    gfx = f"#pragma bank {FIGHTER_BANKS[i]}\n#include <stdint.h>\n" + carr(p + "cells", data)
    report.append(f"OBJ {name}: {len(cells)} コマ＋軌跡 {len(extra)} コマ（{len(data)} バイト）、1 走査線の最大 OBJ {line_max} 個"
                  f"（軌跡のあるコマは {sm_line} 個）、パレット {2 if hair else 1} 本")
    return b1, entry, gfx, pal, line_max


def convert_small(name, size):
    d = json.loads((ART / f"fighters/{name}.json").read_text())
    pal = [hexrgb(c) for c in d["palette"]]
    cells = sheet_cells(ART / f"fighters/{name}.png", pal, size, name)
    return b"".join(obj_bytes(c)[0] for c in cells), pal, d, len(cells)


def main():
    GEN.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(exist_ok=True)
    bg_src, shared_count, names = convert_bg()
    sfiles, sb0 = convert_scenes(shared_count)
    for bank, text in sfiles.items():
        (GEN / ("gfx_scenes.c" if bank == SCENE_BANK else f"gfx_scenes{bank}.c")).write_text(text)
    pfiles, pb0 = convert_patches()
    for bank, text in pfiles.items():
        (GEN / f"gfx_patch{bank}.c").write_text(text)
    b1 = '#include "assets.h"\n' + sb0 + pb0        # バンク 0（対戦の本体のバンク 1 は残りが少ない）
    entries, obj_pals, lines = [], [], []
    for i, name in enumerate(FIGHTERS):
        t, e, gfx, pal, lm = convert_fighter(i, name, names)
        b1 += f"extern const uint8_t f{i}_cells[];\n" + t
        entries.append(e); obj_pals.append(pal); lines.append(lm)
        (GEN / f"gfx_f{i}.c").write_text(gfx)
    fx, fx_pal, fx_d, fx_n = convert_small("fx", 16)
    tx, tx_pal, tx_d, tx_n = convert_small("text", 16)
    sh, sh_pal, _, _ = convert_small("shots", 16)
    cur, cur_pal, _, _ = convert_small("cursor", 32)      # 選択画面の枠と矢印（OBJ）
    if sh_pal != tx_pal:
        errors.append("shots: 飛び道具は文字と同じパレットで描く（OBJ パレットに空きがない）")
    worst = sorted(lines)[-2:]
    total = sum(worst) + 2
    report.append(f"走査線の最悪値: キャラ {worst[0]} + {worst[1]} + 火花 2 = {total} / 上限 {OBJ_LINE_LIMIT}"
                  "（ここに軌跡と飛び道具が加わる。上限を超えた行では OAM の後ろにある軌跡・飛び道具が先に欠け、体は欠けない）")
    report.append("OBJ パレット: 対戦中の 2 人 × 2 本 + 火花・文字・白・ガード = 8 / 8")
    if total > OBJ_LINE_LIMIT:
        errors.append(f"同じ走査線の OBJ が上限を超える: {total} > {OBJ_LINE_LIMIT}")
    sprite_tiles = 64 + len(fx) // 16 + len(sh) // 16 + 32
    report.append(f"OBJ タイル: キャラ 64 + 火花 {len(fx) // 16} + 飛び道具 {len(sh) // 16} + 軌跡 32 = {sprite_tiles} / 128。文字 {len(tx) // 16} / 128 は VRAM の 2 枚目に置く")
    if sprite_tiles > 128 or len(tx) // 16 > 128:
        errors.append("OBJ タイルが 128 枚を超えた")
    white = [(248, 248, 248)] * 3
    guard = [hexrgb(c) for c in fx_d["guard_palette"]]
    opal = []
    for p in (white, white, white, white, fx_pal, tx_pal, white, guard):   # 0-3 は対戦ごとにキャラの色を入れる
        opal += [0] + [rgb555(c) for c in p]
    b1 += f"const chardef_t chars[{len(FIGHTERS)}] = {{" + ",".join(entries) + "};\n"
    b1 += carr("obj_palettes", opal, "uint16_t") + carr("boss_name", names[len(FIGHTERS)][1])
    b1 += carr("cursor_tiles", cur) + carr("cursor_pal", [0] + [rgb555(c) for c in cur_pal], "uint16_t")
    chars = tx_d["chars"]
    for k, s in tx_d["messages"].items():
        b1 += carr("msg_" + k, [chars.index(c) for c in s] + [255])
    (GEN / "assets_b1.c").write_text(b1)
    (GEN / "gfx_stage.c").write_text(bg_src + carr("fx_tiles", fx) + carr("text_tiles", tx) + carr("shot_tiles", sh))
    h = f"""/* tools/convert.py が生成。手で編集しない。 */
#ifndef ASSETS_H
#define ASSETS_H
#include <stdint.h>
typedef struct {{ uint8_t cell, dur; }} frame_t;
typedef struct {{ uint8_t start, count, loop; }} anim_t;
typedef struct {{ uint8_t x, y, w, h; }} box_t;
typedef struct {{ uint8_t damage, hitstop, hitstun, blockstun, push, shake, down, chip; }} attack_t;
typedef struct {{ uint8_t from, to, land, vx, vy, rehit, shot, counter; }} special_t;
typedef struct {{ uint8_t hp, walk_f, walk_b, jump_vy, jump_vx, gravity; }} stats_t;
typedef struct {{
    const frame_t *frames; const anim_t *anims; const box_t *hurt; const box_t *hit;
    const uint8_t *mask; const uint8_t *top; const uint8_t *smear; const uint8_t *smask; const attack_t *attacks; stats_t stats; special_t sp; const uint8_t *cells; uint8_t bank;
    uint16_t pal[8]; uint8_t name_l[{NAME_LEN}], name_r[{NAME_LEN}];
}} chardef_t;
#define CHAR_COUNT {len(FIGHTERS)}
#define BASE_COUNT {BASE_COUNT}          /* 最初から選べる人数。chars[BASE_COUNT] は社長 */
#define NAME_LEN {NAME_LEN}
enum {{ {", ".join("A_" + a.upper() for a in ANIMS)}, A_COUNT }};
enum {{ ATK_LIGHT, ATK_HEAVY, ATK_JUMP, ATK_SPECIAL }};
typedef struct {{ const uint8_t *tiles; uint8_t ntiles; const uint8_t *map; const uint8_t *attr; const uint16_t *pal; }} stage_t;
#define GFX_BANK 2
#define SCENE_BANK {SCENE_BANK}
#define SHARED_TILE_COUNT {shared_count}
#define STAGE_COUNT {len(STAGES)}
#define ROSTER_PAGES {ROSTER_PAGES}       /* 出勤者の紹介の画面数。その次がタイトル */
enum {{ {", ".join("SC_" + n.upper() for n in SCENES)} }};
/* 場面の途中で貼り替える絵。選ばれた 1 つぶんだけを VRAM の 2 枚目へ送る */
typedef struct {{ const uint8_t *tiles; const uint8_t *attr; const uint16_t *pal; uint8_t bank, slot, w, h; }} patch_t;
enum {{ {", ".join("PT_" + g.upper() for g in PATCHES)} }};
extern const patch_t patches[];
extern const uint16_t sky_night[], sky_day[], sun_pal[];
extern const uint8_t sun_tiles[], scene_banks[];
#define SUN_BANK 10
#define SUN_TILES 64
#define STAGE_W_TILES 32
#define STAGE_H_TILES 18
#define BAR_TILE 0
#define HUD_PAL 7
#define FX_TILE 64
#define FX_TILE_COUNT {len(fx) // 16}
#define SHOT_TILE {64 + len(fx) // 16}        /* 飛び道具: 8x16 が 2 種（レシート、封筒） */
#define SHOT_TILE_COUNT {len(sh) // 16}
#define SMEAR_TILE {64 + len(fx) // 16 + len(sh) // 16}       /* 振りの軌跡: 1 人 16 枚 */
#define TEXT_TILE 0            /* 文字は VRAM の 2 枚目（OBJ の属性で S_BANK を立てる） */
#define TEXT_TILE_COUNT {len(tx) // 16}
#define PAL_FX 4
#define PAL_TEXT 5
#define PAL_WHITE 6
#define PAL_GUARD 7
extern const chardef_t chars[CHAR_COUNT];
extern const uint16_t obj_palettes[];
extern const uint8_t boss_name[];
extern const stage_t stages[], scenes[];
extern const uint8_t shared_tiles[], hud_map[], fx_tiles[], text_tiles[], shot_tiles[], cursor_tiles[];
extern const uint16_t cursor_pal[];
{"".join(f"extern const uint8_t msg_{k}[];" + chr(10) for k in tx_d["messages"])}#endif
"""
    (GEN / "assets.h").write_text(h)
    text = "\n".join(report + ["", "問題: " + ("なし" if not errors else "")] + errors) + "\n"
    (BUILD / "art-report.txt").write_text(text)
    print(text, end="")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
