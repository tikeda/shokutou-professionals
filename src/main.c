/* バンク 0（常に見えている領域）。絵の転送と割り込みだけを置く。 */
#include <gb/gb.h>
#include <gb/cgb.h>
#include "gen/assets.h"
#include "game.h"

/* 別バンクにあるコマの絵を OBJ 用 VRAM へ送る。 */
void vram_sprite(uint8_t bank, uint8_t first, uint8_t n, const uint8_t *src) NONBANKED {
    uint8_t save = CURRENT_BANK;
    SWITCH_ROM(bank);
    set_sprite_data(first, n, src);
    SWITCH_ROM(save);
}

/* 全ステージで共通の絵（体力バー、HUD、火花、文字）。 */
void load_shared(void) NONBANKED {
    uint8_t save = CURRENT_BANK;
    SWITCH_ROM(GFX_BANK);
    set_bkg_data(0, SHARED_TILE_COUNT, shared_tiles);
    VBK_REG = VBK_TILES;
    set_win_tiles(0, 0, 20, 2, hud_map);
    VBK_REG = VBK_ATTRIBUTES;
    fill_win_rect(0, 0, 20, 2, HUD_PAL);
    VBK_REG = VBK_TILES;
    set_sprite_data(FX_TILE, FX_TILE_COUNT, fx_tiles);
    set_sprite_data(SHOT_TILE, SHOT_TILE_COUNT, shot_tiles);
    VBK_REG = VBK_BANK_1;
    set_sprite_data(TEXT_TILE, TEXT_TILE_COUNT, text_tiles);
    VBK_REG = VBK_BANK_0;
    SWITCH_ROM(save);
}

/* ステージの絵とパレットを載せ替える。画面を消している間に呼ぶ。 */
void load_stage(uint8_t i) NONBANKED {
    uint8_t save = CURRENT_BANK;
    const stage_t *s;
    SWITCH_ROM(GFX_BANK);
    s = &stages[i];
    set_bkg_palette(0, 8, s->pal);
    set_bkg_data(SHARED_TILE_COUNT, s->ntiles, s->tiles);
    VBK_REG = VBK_TILES;
    set_bkg_tiles(0, 0, STAGE_W_TILES, STAGE_H_TILES, s->map);
    VBK_REG = VBK_ATTRIBUTES;
    set_bkg_tiles(0, 0, STAGE_W_TILES, STAGE_H_TILES, s->attr);
    VBK_REG = VBK_TILES;
    SWITCH_ROM(save);
}

/* オープニングやタイトルの 1 枚絵（160x144）を載せる。色は pal に写すだけで、出すのは呼び出し側。画面を消している間に呼ぶ。 */
void load_scene(uint8_t i, uint16_t *pal) NONBANKED {
    uint8_t save = CURRENT_BANK, k;
    const stage_t *s;
    s = &scenes[i];                     /* 一覧はバンク 0。絵は場面ごとのバンク */
    SWITCH_ROM(scene_banks[i]);
    set_bkg_data(SHARED_TILE_COUNT, s->ntiles, s->tiles);
    VBK_REG = VBK_TILES;
    set_bkg_tiles(0, 0, 20, 18, s->map);
    VBK_REG = VBK_ATTRIBUTES;
    set_bkg_tiles(0, 0, 20, 18, s->attr);
    VBK_REG = VBK_TILES;
    for (k = 0; k != 32; k++) pal[k] = s->pal[k];
    SWITCH_ROM(save);
}

/* 貼り替える絵（立ち姿や文）の v 番目を、VRAM の 2 枚目の決まった置き場所へ送る。 */
void patch_tiles(uint8_t g, uint8_t v) NONBANKED {
    uint8_t save = CURRENT_BANK, n;
    const patch_t *p = &patches[g];
    n = p->w * p->h;
    SWITCH_ROM(p->bank);
    VBK_REG = VBK_BANK_1;
    set_bkg_data(p->slot, n, p->tiles + (((uint16_t)v * n) << 4));
    VBK_REG = VBK_BANK_0;
    SWITCH_ROM(save);
}

/* 立ち姿の色。8x8 ごとのパレット（服は palno、髪は palno + 1）を (x, y) からの枠に書き、2 本ぶんの色を pal に写す。 */
void patch_look(uint8_t g, uint8_t v, uint8_t x, uint8_t y, uint8_t palno, uint16_t *pal) NONBANKED {
    static uint8_t buf[80];
    uint8_t save = CURRENT_BANK, n, k;
    const patch_t *p = &patches[g];
    n = p->w * p->h;
    SWITCH_ROM(p->bank);
    for (k = 0; k != n; k++) buf[k] = (palno + p->attr[(uint16_t)v * n + k]) | 0x08;
    for (k = 0; k != 8; k++) pal[k] = p->pal[(v << 3) + k];
    SWITCH_ROM(save);
    VBK_REG = VBK_ATTRIBUTES;
    set_bkg_tiles(x, y, p->w, p->h, buf);
    VBK_REG = VBK_TILES;
}

/* 対戦用の 1 コマ（32x32）を、背景の (x, y) からの 4x4 タイルに描く。エンディングで 5 人を並べるのに使う。
   絵は VRAM の 2 枚目の slot 番目の枠（16 枚）へ送る。8x16 の枠ごとに、服のパレット palno か髪のパレット hairno を選ぶ。
   コマを替えるときは、いま出していない枠へ絵を送ってから、タイルの番号を切り替える（描いている途中の絵を見せない）。 */
void bg_cell(uint8_t slot, uint8_t ch, uint8_t cell, uint8_t x, uint8_t y, uint8_t palno, uint8_t hairno) NONBANKED {
    static uint8_t buf[16];
    uint8_t save = CURRENT_BANK, k, a, top;
    const chardef_t *c = &chars[ch];
    SWITCH_ROM(c->bank);
    VBK_REG = VBK_BANK_1;
    set_bkg_data(slot << 4, 16, c->cells + ((uint16_t)cell << 8));
    SWITCH_ROM(save);
    top = c->top[cell];
    for (k = 0; k != 8; k++, top >>= 1) {       /* OBJ の並び（8x16 の枠が横 4 × 縦 2、枠の中は上・下）を、背景の並びに直す */
        a = ((top & 1) ? hairno : palno) | 0x08;
        buf[((k & 4) << 1) + (k & 3)] = a; buf[((k & 4) << 1) + 4 + (k & 3)] = a;
    }
    set_bkg_tiles(x, y, 4, 4, buf);             /* VBK が 1 のままなので、パレットの面に書かれる */
    VBK_REG = VBK_TILES;
    for (k = 0; k != 8; k++) {
        a = (slot << 4) + (k << 1);
        buf[((k & 4) << 1) + (k & 3)] = a; buf[((k & 4) << 1) + 4 + (k & 3)] = a + 1;
    }
    set_bkg_tiles(x, y, 4, 4, buf);
}

/* オープニング・タイトル・選択画面・エンディング（バンク 2）を、対戦の本体（バンク 1）から呼ぶための入口。 */
/* 解放の記録。カートリッジの RAM の先頭 3 バイト（目印 2 バイトと値）。目印が無ければ未解放として扱う。 */
uint8_t unlocked;
#define SAVE ((uint8_t *)0xA000)
static void save_load(void) NONBANKED {
    ENABLE_RAM; SWITCH_RAM(0);
    unlocked = (SAVE[0] == 'S' && SAVE[1] == 'P' && SAVE[2] == 1);
    DISABLE_RAM;
}
void save_unlock(void) NONBANKED {
    ENABLE_RAM; SWITCH_RAM(0);
    SAVE[0] = 'S'; SAVE[1] = 'P'; SAVE[2] = 1;
    DISABLE_RAM;
    unlocked = 2;
}

void front(uint8_t mode) NONBANKED {
    uint8_t save = CURRENT_BANK;
    SWITCH_ROM(GFX_BANK);
    front_b(mode);
    SWITCH_ROM(save);
}

uint8_t hud_on;       /* 対戦中だけ 1。オープニングとタイトルでは HUD を出さない */

/* HUD はウィンドウ面の上 16px だけに出す。15 行目の描画が終わったらウィンドウを切る。 */
/* 夜明けの空（sky_on が 1 の間）: 同じ割り込みで、空の色を 4 行ごとに塗り替える。24 行目から 10 段、64 行目から下は 5 人の後ろの色。 */
uint8_t sky_on, sky_i;
uint16_t sky_cur[SKY_N];

static void sky_put(uint8_t i) {
    uint8_t s = BCPS_REG;                       /* 本体がパレットを書いている途中かもしれないので、書き込み位置は元に戻す */
    BCPS_REG = 0x80;
    BCPD_REG = (uint8_t)sky_cur[i];
    BCPD_REG = (uint8_t)(sky_cur[i] >> 8);
    BCPS_REG = s;
}

void hud_isr(void) NONBANKED {
    while (STAT_REG & STATF_BUSY) {}
    while ((STAT_REG & 0x03) != 0) {}
    if (sky_on) {
        if (sky_i < SKY_N) {
            sky_put(sky_i);
            sky_i++;
            LYC_REG = sky_i == SKY_N ? 15 : LYC_REG + 4;
        }
        return;
    }
    LCDC_REG &= ~LCDCF_WINON;
}

void vbl_isr(void) NONBANKED {
    if (sky_on) { sky_put(0); sky_i = 1; LYC_REG = 23; }
    if (hud_on) LCDC_REG |= LCDCF_WINON;
    SCX_REG = scroll_x;
    SCY_REG = scroll_y;
}

void main(void) {
    DISPLAY_OFF;
    if (_cpu == CGB_TYPE) cpu_fast();
    SPRITES_8x16;
    load_shared();
    WX_REG = 7;
    WY_REG = 0;
    CRITICAL {
        LYC_REG = 15;
        STAT_REG |= STATF_LYC;
        add_LCD(hud_isr);
        add_VBL(vbl_isr);
    }
    set_interrupts(VBL_IFLAG | LCD_IFLAG);
    SWITCH_ROM(1);
    save_load();
    game_main();
}
