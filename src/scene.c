/* 対戦の外の場面: オープニング、タイトル、選択画面、エンディング。
   オープニングとタイトルは、曲のステップ（16 分音符）に合わせて場面と演出を進める。
   演出は背景パレットの書き換えで行う（行ごとに現れる、白く光る、点滅）。
   選択画面とエンディングでは、立ち姿と文だけを貼り替える（絵は VRAM の 2 枚目の決まった置き場所に送る）。 */
#pragma bank 2   /* 絵と同じバンク。対戦の本体（バンク 1）からは main.c の opening() 経由で呼ぶ */
#include <gb/gb.h>
#include <gb/cgb.h>
#include "gen/assets.h"
#include "gen/music.h"
#include "game.h"

enum { FROM_BLACK, FROM_WHITE, HIDDEN, FLASH, SHADE };

static uint16_t tpal[32], tmp[4], shade;     /* いまの場面の本来の色と、書き込み用。shade は影絵の色 */
uint16_t mus_step;                      /* 曲の位置（検証スクリプトからも読む） */
uint8_t scene_now;                      /* いま出している 1 枚絵（検証スクリプトから読む） */
static uint8_t mus_t, pad_prev, shake_t, lv[7];
static uint16_t mus_loop = MUS_LOOP, mus_end = MUS_END;     /* いま鳴らしている曲のくり返す範囲と、16 分音符 1 つのフレーム数 */
static uint8_t mus_speed = MUS_SPEED;

/* 曲を start から鳴らす。end まで来たら loop へ戻る。 */
static void play(uint16_t start, uint16_t loop, uint16_t end, uint8_t speed) {
    mus_step = start - 1; mus_t = speed - 1;
    mus_loop = loop; mus_end = end; mus_speed = speed;
}
#define PLAY_TITLE(from) play(from, MUS_LOOP, MUS_END, MUS_SPEED)

/* パレット n を、黒または白から l/8 だけ本来の色に近づけて出す。HIDDEN は地の色で塗りつぶし（明るさは l/8）、FLASH は地以外を白にする。
   SHADE は地以外を影の色にする（影絵）。 */
static void pal_set(uint8_t n, uint8_t l, uint8_t mode) {
    uint8_t k, r, g, b;
    uint16_t c;
    for (k = 0; k != 4; k++) {
        c = tpal[(n << 2) + (mode == HIDDEN ? 0 : k)];
        if (mode == FLASH && k) c = 0x7FFF;
        if (mode == SHADE && k) c = shade;
        r = c & 31; g = (c >> 5) & 31; b = (c >> 10) & 31;
        if (mode == FROM_BLACK || mode == HIDDEN || mode == SHADE) { r = (r * l) >> 3; g = (g * l) >> 3; b = (b * l) >> 3; }
        else if (mode == FROM_WHITE) {
            r = 31 - (((31 - r) * l) >> 3); g = 31 - (((31 - g) * l) >> 3); b = 31 - (((31 - b) * l) >> 3);
        }
        tmp[k] = r | ((uint16_t)g << 5) | ((uint16_t)b << 10);
    }
    if (sky_on && !n) {                 /* 夜明けの空は割り込みが塗っている。いま出ている段の色を壊さない */
        CRITICAL { tmp[0] = sky_cur[sky_i - 1]; set_bkg_palette(0, 1, tmp); }
        return;
    }
    set_bkg_palette(n, 1, tmp);
}

static void pal_all(uint8_t l, uint8_t mode) {
    uint8_t n;
    for (n = 0; n != 7; n++) pal_set(n, l, mode);
}

static void music_tick(void) {
    uint8_t n;
    uint16_t fq;
    if (++mus_t < mus_speed) return;
    mus_t = 0;
    if (++mus_step == mus_end) mus_step = mus_loop;
    n = mus_bass[mus_step];
    if (n > 1) {
        fq = mus_freq[n];
        NR10_REG = 0; NR11_REG = 0x80; NR12_REG = 0x93; NR13_REG = (uint8_t)fq; NR14_REG = 0x80 | (uint8_t)(fq >> 8);
    }
    n = mus_lead[mus_step];
    if (n == 1) NR22_REG = 0;
    else if (n > 1) {
        fq = mus_freq[n];
        NR21_REG = 0x40; NR22_REG = 0xB5; NR23_REG = (uint8_t)fq; NR24_REG = 0x80 | (uint8_t)(fq >> 8);
    }
    n = mus_drum[mus_step];
    if (n == 1) { NR41_REG = 0; NR42_REG = 0xC1; NR43_REG = 0x56; NR44_REG = 0x80; }
    else if (n == 2) { NR41_REG = 0; NR42_REG = 0xA2; NR43_REG = 0x33; NR44_REG = 0x80; }
    else if (n == 3) { NR41_REG = 0; NR42_REG = 0x51; NR43_REG = 0x11; NR44_REG = 0x80; }
}

#define ON_STEP(s) (mus_t == 0 && mus_step == (s))

/* 1 フレーム進める。このフレームで押されたボタンを返す。 */
static uint8_t frame(void) {
    uint8_t pad, e;
    if (shake_t) { shake_t--; scroll_x = !shake_t ? 0 : ((shake_t & 2) ? 2 : 254); }
    vsync();
    music_tick();
    pad = joypad(); e = pad & ~pad_prev; pad_prev = pad;
    return e;
}

static void boom(void) {
    NR41_REG = 0; NR42_REG = 0xF3; NR43_REG = 0x63; NR44_REG = 0x80;
    NR10_REG = 0x7C; NR11_REG = 0x80; NR12_REG = 0xF3; NR13_REG = 0; NR14_REG = 0x85;
    shake_t = 10;
}

static void show(uint8_t i) {
    DISPLAY_OFF;
    load_scene(i, tpal);
    scene_now = i;
    scroll_x = 0; scroll_y = 0; shake_t = 0;
}

/* 文が 1 行ずつ現れる。最後の行だけ、どんと出す。 */
static uint8_t scene_intro(void) {
    static const uint8_t at[4] = {1, 20, 40, 60};
    uint8_t n, t = 0;
    show(0);
    for (n = 0; n != 7; n++) lv[n] = 0;
    pal_all(0, FROM_BLACK);
    DISPLAY_ON;
    for (;;) {
        if (frame() & J_START) return 1;
        if (mus_step >= MUS_ROSTER) return 0;
        t++;
        if (mus_step >= MUS_ROSTER - 4) {
            if (!(t & 1)) for (n = 1; n != 5; n++) if (lv[n]) pal_set(n, --lv[n], FROM_BLACK);
            continue;
        }
        if (ON_STEP(at[3])) boom();
        for (n = 0; n != 4; n++)
            if (mus_step >= at[n] && lv[n + 1] < 8 && (n == 3 || !(t & 3))) pal_set(n + 1, ++lv[n + 1], FROM_BLACK);
    }
}

/* 出勤者を 2 人ずつ、ROSTER_PAGES 画面に分けて見せる。拍に合わせて 1 人ずつ、白く光ってから現れる。最後は画面ごと白く飛ばす。 */
static uint8_t scene_roster(void) {
    static const uint8_t start[3] = {0, 11, 22};            /* 各画面が始まるステップ */
    static const uint8_t at[6] = {3, 7, 14, 18, 25, 27};    /* 1 人ずつ現れるステップ。最後の影は半拍早く出す（白く飛ぶ前に見える時間を取る） */
    uint8_t n, fl = 0, who = 0, w = 8, page = 0;
    for (;;) {
        if (page != ROSTER_PAGES && mus_step >= MUS_ROSTER + start[page]) {     /* 画面を切り替える */
            show(1 + page);
            pal_set(0, 8, FROM_BLACK); pal_set(5, 8, FROM_BLACK);
            for (n = 1; n != 5; n++) pal_set(n, 8, HIDDEN);
            DISPLAY_ON;
            page++; fl = 0;
        }
        if (frame() & J_START) return 1;
        if (mus_step >= MUS_LOOP) return 0;
        for (n = 0; n != sizeof(at); n++)                       /* 6 人目は影だけの人（まだ選べない社長） */
            if (ON_STEP(MUS_ROSTER + at[n])) {
                boom(); fl = 5; who = n & 1;
                pal_set(who + 1, 8, FLASH); pal_set(who + 3, 8, FLASH);
            }
        if (fl && --fl == 0) { pal_set(who + 1, 8, FROM_BLACK); pal_set(who + 3, 8, FROM_BLACK); }
        if (mus_step >= MUS_LOOP - 2 && w) pal_all(--w, FROM_WHITE);
    }
}

/* 白から色が戻ってロゴが出る。PRESS START は拍で点滅。START で 1、放っておくと 0（オープニングをもう一度）。 */
static uint8_t scene_title(void) {
    uint8_t n, w = 0, t = 0, on = 1, loops = 0;
    show(SC_TITLE);
    pal_all(0, FROM_WHITE);
    DISPLAY_ON;
    boom(); shake_t = 16;
    for (;;) {
        if ((frame() & J_START) && w == 8) break;
        t++;
        if (w < 8) { if (!(t & 1)) pal_all(++w, FROM_WHITE); continue; }
        n = (mus_step & 4) ? 0 : 1;
        if (n != on) { on = n; pal_set(6, 8, n ? FROM_BLACK : HIDDEN); }
        if (ON_STEP(MUS_END - 1) && ++loops == 5) {
            for (w = 8; w; ) { pal_all(--w, FROM_BLACK); frame(); frame(); frame(); }
            return 0;
        }
    }
    boom();
    for (w = 8; w; ) { pal_all(--w, FROM_WHITE); frame(); frame(); }
    return 1;
}

/* ---------- 選択画面 ---------- */
/* 左に立ち姿、右に名前・特徴・強さの目安、下に 6 人の顔のパネルと難易度。
   人を選ぶ段（左右で人、A か下で難易度へ）と、難易度を選ぶ段（左右で難易度、B か上で戻る）の 2 段。START はどちらの段でも、そのまま始める。
   背景パレットは 8 本とも使っているので、選んでいる顔の枠と難易度の矢印は OBJ で出す。 */
#define SEL_X 0         /* 立ち姿の枠の左上（タイル） */
#define SEL_Y 2
#define FACE_X 1        /* 顔のパネル: 左端の列と上端の行（タイル）。1 枚 3x3 */
#define FACE_Y 13
#define LV_PY 130       /* 難易度の矢印の上端（px） */
static const uint8_t lv_px[3] = {18, 70, 108};      /* 難易度の字の左端（px）。tools/make_menu.py の LEVEL_X と合わせる */

static void blip(uint8_t hi) { NR21_REG = 0x80; NR22_REG = 0x91; NR23_REG = hi ? 0xD6 : 0xAC; NR24_REG = 0x87; }

static void pal8(uint8_t l, uint8_t mode) {
    uint8_t n;
    for (n = 0; n != 8; n++) pal_set(n, l, mode);
}

/* 立ち姿・名前と特徴・必殺技の名前を、選んでいる人のものに貼り替える。立ち姿は送っている間、台の色で隠す。 */
static void sel_person(uint8_t ch) {
    pal_set(1, 8, HIDDEN); pal_set(2, 8, HIDDEN);
    patch_tiles(PT_PORTRAIT, ch);
    patch_tiles(PT_INFO, ch);
    patch_tiles(PT_SP, ch);
    patch_look(PT_PORTRAIT, ch, SEL_X, SEL_Y, 1, tpal + 4);
    tpal[4] = tpal[8] = tpal[12];                   /* 立ち姿の地は台の色（顔のパネルの地と同じ） */
    VBK_REG = VBK_ATTRIBUTES;                       /* 枠の左右の 1 列は台の外なので、画面の地の色にする */
    fill_bkg_rect(SEL_X, SEL_Y, 1, 8, 0x08); fill_bkg_rect(SEL_X + 9, SEL_Y, 1, 8, 0x08);
    VBK_REG = VBK_TILES;
}

/* 顔の枠（24x24。8x16 の OBJ を 3 列 × 2 段）を ch 人目のパネルに、矢印を lv 番目の難易度の左に置く。 */
static void cursor(uint8_t ch, uint8_t lv, uint8_t arrow) {
    uint8_t k, x = ((FACE_X + ch * 3) << 3) + 8, y = (FACE_Y << 3) + 16;
    for (k = 0; k != 3; k++) {
        shadow_OAM[k].y = y; shadow_OAM[k].x = x + (k << 3); shadow_OAM[k].tile = k << 1; shadow_OAM[k].prop = 0;
        shadow_OAM[k + 3].y = y + 16; shadow_OAM[k + 3].x = x + (k << 3); shadow_OAM[k + 3].tile = 8 + (k << 1); shadow_OAM[k + 3].prop = 0;
    }
    shadow_OAM[6].y = arrow ? LV_PY + 16 : 0; shadow_OAM[6].x = lv_px[lv] + 1;        /* 三角は枠の左から 1〜4px 目。字の 3px 手前に先がくる */ shadow_OAM[6].tile = 6; shadow_OAM[6].prop = 0;
}

/* 決めて 1、B でタイトルへ戻るなら 0。前に選んだ人と難易度から始める。 */
static uint8_t scene_select(void) {
    uint8_t e, w, t = 0, fl = 0, step = 0, ch = p1char, lv = level, count = unlocked ? CHAR_COUNT : BASE_COUNT;
    show(SC_SELECT);
    patch_tiles(PT_FACE6, unlocked ? 1 : 0);        /* 6 枚目のパネル: 解放前は「？」、解放後は社長の顔（パレット 7） */
    if (unlocked) { VBK_REG = VBK_ATTRIBUTES; fill_bkg_rect(FACE_X + 15, FACE_Y, 3, 3, 0x0F); VBK_REG = VBK_TILES; }
    for (w = 0; w != 40; w++) shadow_OAM[w].y = 0;
    set_sprite_data(0, 16, cursor_tiles);
    set_sprite_palette(0, 1, cursor_pal);
    play(MUS_SEL, MUS_SEL, MUS_SEL_END, 7);
    sel_person(ch);
    pal8(0, FROM_BLACK);
    DISPLAY_ON;
    for (w = 0; w != 8; ) { pal8(++w, FROM_BLACK); frame(); frame(); }
    cursor(ch, lv, 1);
    SHOW_SPRITES;
    for (;;) {
        e = frame(); t++;
        cursor(ch, lv, !step || (t & 8));           /* 難易度を選ぶ段では、矢印が点滅する */
        if (fl && --fl == 0) { pal_set(1, 8, FROM_BLACK); pal_set(2, 8, FROM_BLACK); }
        if (e & J_START) break;
        if (!step) {
            if (e & (J_LEFT | J_RIGHT)) {
                if (e & J_LEFT) ch = ch ? ch - 1 : count - 1;
                else if (++ch == count) ch = 0;
                cursor(ch, lv, 1);
                sel_person(ch);
                pal_set(1, 8, FLASH); pal_set(2, 8, FLASH); fl = 4;      /* 白く光ってから現れる */
                blip(0);
            }
            if (e & (J_A | J_DOWN)) { step = 1; blip(1); }
            else if (e & J_B) {
                HIDE_SPRITES;
                for (w = 8; w; ) { pal8(--w, FROM_BLACK); frame(); frame(); }
                return 0;
            }
        } else {
            if ((e & J_LEFT) && lv) { lv--; blip(1); }
            if ((e & J_RIGHT) && lv != 2) { lv++; blip(1); }
            if (e & J_A) break;
            if (e & (J_B | J_UP)) { step = 0; blip(0); }
        }
    }
    p1char = ch; level = lv;
    boom();
    cursor(ch, lv, 1);
    pal_set(1, 8, FLASH); pal_set(2, 8, FLASH);
    for (w = 0; w != 10; w++) frame();
    HIDE_SPRITES;
    for (w = 8; w; ) { pal8(--w, FROM_WHITE); frame(); frame(); }
    for (w = 0; w != 7; w++) shadow_OAM[w].y = 0;
    return 1;
}

/* ---------- エンディング ---------- */
#define END_X 5
#define END_Y 3

/* n フレーム待つ。A か START が押されたら、そこで切り上げる。 */
static void hold(uint16_t n) {
    while (n--) if (frame() & (J_A | J_START)) return;
}

static void wait(uint8_t n) { while (n--) frame(); }

static void fade(uint8_t n, uint8_t in) {
    uint8_t w;
    for (w = 0; w != 8; w++) { pal_set(n, in ? w + 1 : 7 - w, in ? FROM_BLACK : HIDDEN); frame(); frame(); }
}

/* 見出しを v 番目に替えて、どんと出す。n は見出しのパレット。 */
static void headline(uint8_t v, uint8_t n) {
    pal_set(n, 8, HIDDEN);
    patch_tiles(PT_HEAD, v);
    boom(); pal_set(n, 8, FLASH); wait(5);
    pal_set(n, 8, FROM_BLACK);
}

/* 立ち姿と、その人に添える文（貼り替える絵 g の v 番目）を替える。白く光ってから現れる。 */
static void say(uint8_t ch, uint8_t g, uint8_t v) {
    pal_set(3, 8, HIDDEN); pal_set(4, 8, HIDDEN); pal_set(2, 8, HIDDEN);
    patch_tiles(PT_PORTRAIT, ch);
    patch_tiles(g, v);
    patch_look(PT_PORTRAIT, ch, END_X, END_Y, 3, tpal + 12);
    tpal[12] = tpal[16] = tpal[0];                              /* 立ち姿の地は空の色 */
    boom(); pal_set(3, 8, FLASH); pal_set(4, 8, FLASH); wait(5);
    pal_set(3, 8, FROM_BLACK); pal_set(4, 8, FROM_BLACK);
    fade(2, 1);
}

/* 朝日（64x64 の OBJ）を、左上が (x, y) の位置に置く。背景の色 1〜3（屋上、人、字）の後ろに回る。 */
static void sun_at(uint8_t x, uint8_t y) {
    uint8_t k;
    CRITICAL {                          /* 途中で画面の切り替わりが来ると、段ごとに高さがずれて横線が入る */
        for (k = 0; k != 32; k++) {
            shadow_OAM[k].y = y + 16 + (k >> 3 << 4);
            shadow_OAM[k].x = x + 8 + ((k & 7) << 3);
            shadow_OAM[k].tile = k << 1;
            shadow_OAM[k].prop = S_PRIORITY;
        }
    }
}

/* 色 c を、黒（white が 0）または白から l/8 だけ本来の色に近づける。 */
static uint16_t tone(uint16_t c, uint8_t l, uint8_t white) {
    uint8_t k, v;
    uint16_t o = 0;
    for (k = 0; k != 15; k += 5) {
        v = (c >> k) & 31;
        v = white ? 31 - (((31 - v) * l) >> 3) : (v * l) >> 3;
        o |= (uint16_t)v << k;
    }
    return o;
}

/* 夜明けの空。sky_base は 12 段の本来の色で、夜（step 0）から朝（step 8）へ寄せて決める。
   空以外のパレットの 1 色目もそろえる: 5 人の後ろはいちばん下の段、見出し（パレット 7。head が 1 の間）はいちばん上の段。 */
static uint16_t sky_base[SKY_N];

static void sky_mix(uint8_t step, uint8_t head) {
    uint8_t k, c, p, q;
    uint16_t v;
    for (k = 0; k != SKY_N; k++) {
        v = 0;
        for (c = 0; c != 15; c += 5) {
            p = (sky_night[k] >> c) & 31; q = (sky_day[k] >> c) & 31;
            v |= (uint16_t)(p + (((int16_t)q - p) * step >> 3)) << c;
        }
        sky_base[k] = v;
    }
    for (k = 0; k != 8; k++) tpal[k << 2] = sky_base[SKY_N - 1];
    if (head) tpal[28] = sky_base[0];
}

/* 空を明るさ l/8 で出す（white が 1 なら白から）。 */
static void sky(uint8_t l, uint8_t white) {
    static uint16_t b[SKY_N];
    uint8_t k;
    for (k = 0; k != SKY_N; k++) b[k] = tone(sky_base[k], l, white);
    CRITICAL { for (k = 0; k != SKY_N; k++) sky_cur[k] = b[k]; }
}

static void sun_tone(uint8_t l) {
    uint8_t k;
    for (k = 1; k != 4; k++) tmp[k] = tone(sun_pal[k], l, 1);
    set_sprite_palette(0, 1, tmp);
}

/* 夜明けの場面の 5 人。対戦用の絵を背景に並べる（1 人 32px、5 人で画面の幅ちょうど）。
   パレットは 8 本を 5 人で使い切る（服 5 本＋髪 3 本）。空の色は、どのパレットでも 1 色目。
   影絵の間は全員をパレット 0 で描き、見出しにパレット 7 を貸す。 */
#define RUN_Y 8         /* 5 人の枠の上端（タイル）。足元は屋上の縁 */
static uint8_t rp[BASE_COUNT], rh[BASE_COUNT], rfi[BASE_COUNT], rslot[BASE_COUNT];

static void runner(uint8_t k, uint8_t walk, uint8_t color) {
    const chardef_t *c = &chars[k];
    const anim_t *an = &c->anims[walk ? A_WALK : A_IDLE];
    if (rfi[k] >= an->count) rfi[k] = 0;
    rslot[k] ^= 1;                      /* 1 人に枠を 2 つ。出していないほうへ描いてから切り替える */
    bg_cell((k << 1) | rslot[k], k, c->frames[an->start + rfi[k]].cell, k << 2, RUN_Y, color ? rp[k] : 0, color ? rh[k] : 0);
    rfi[k]++;
}

/* AI に勝った後。
   1. 夜の屋上に「ＡＩは止まった」
   2. 勝った人から順に 5 人が 1 人ずつ現れる。その職種がいなければ何が起きるかを 1 行ずつ
   3. 屋上に 5 人の影が並ぶ。後ろから朝日が昇り、空が明ける。「明日も、ともに働く」
   4. 影に色が戻り、5 人が走り出す。朝日が動いていき、5 人が画面の外へ出る
   5. 白く飛んで、最後の 1 枚絵「おつかれさまでした」 */
/* 夜の屋上。空と街だけが暗がりから出て、見出し v がどんと出る。 */
static void night(uint8_t v) {
    uint8_t k, w;
    play(MUS_EA, MUS_EA, MUS_EB, 8);
    show(SC_ENDING);
    patch_tiles(PT_HEAD, 2);                                    /* 見出しの枠は、出すまで空にしておく */
    tpal[12] = tpal[16] = tpal[0];
    pal_all(0, HIDDEN);
    DISPLAY_ON;
    for (w = 0; w != 8; ) {
        ++w;
        pal_set(0, w, FROM_BLACK);
        for (k = 1; k != 5; k++) pal_set(k, w, HIDDEN);
        wait(3);
    }
    hold(30);
    headline(v, 1);
    hold(50);
}

/* 最後の相手の前: 夜の屋上で、社長と短く言葉を交わす（社長 → 自分 → 社長）。A か START で先へ送れる。 */
static void scene_talk(void) {
    uint8_t w;
    night(3);
    say(BASE_COUNT, PT_TALK, 0); hold(160);
    say(p1char, PT_TALK, 1 + p1char); hold(160);
    say(BASE_COUNT, PT_TALK, 7); hold(160);
    for (w = 8; w; ) { pal_all(--w, FROM_BLACK); wait(3); }
}

static void scene_ending(void) {
    uint8_t k, w, n, x, y, t, g;
    uint16_t dx;
    night(0);
    if (p1char >= BASE_COUNT) { say(p1char, PT_LINE, p1char); hold(130); }    /* 社長でクリアしたら、最初に社長。その後に戦ってきた 5 人 */
    for (k = 0; k != BASE_COUNT; k++) {                         /* 自分 → 戦ってきた 4 人 */
        w = p1char + k;
        if (w >= BASE_COUNT) w -= BASE_COUNT;
        say(w, PT_LINE, w);
        hold(130);
    }
    for (w = 8; w; ) { pal_all(--w, FROM_BLACK); wait(3); }     /* 最後の 1 人ごと暗くする */

    /* ---- 夜明け ---- */
    show(SC_DAWN);
    play(MUS_EB, MUS_EB, MUS_EC, 8);
    shade = chars[0].pal[1];                   /* 影と屋上は、営業の輪郭の色（色が戻っても屋上の色が変わらない） */
    t = get_bkg_tile_xy(0, 0); g = get_bkg_tile_xy(0, 17);
    fill_bkg_rect(20, 0, 12, 12, t); fill_bkg_rect(20, 12, 12, 6, g);       /* 画面の外の列も空と屋上にしておく（横に動かすので） */
    VBK_REG = VBK_ATTRIBUTES; fill_bkg_rect(20, 0, 12, 18, 0); VBK_REG = VBK_TILES;
    n = 0;
    for (k = 0; k != BASE_COUNT; k++) {
        rp[k] = n++;
        rh[k] = chars[k].pal[6] != chars[k].pal[2] ? n++ : rp[k];
        rfi[k] = 0;
        runner(k, 0, 0);
    }
    sky_mix(0, 1); sky(0, 0);
    tpal[29] = 0x1422; tpal[30] = 0x127F; tpal[31] = 0x47DF;   /* 見出し: 縁、塗りの下、塗りの上 */
    vram_sprite(SUN_BANK, 0, SUN_TILES, sun_tiles);
    set_sprite_palette(0, 1, sun_pal);
    for (k = 0; k != 40; k++) shadow_OAM[k].y = 0;
    x = 48; y = 100;                                            /* 朝日は屋上の後ろに隠れたところから */
    sun_at(x, y);
    pal8(0, HIDDEN);
    sky_i = 1; sky_on = 1;
    SHOW_SPRITES;
    DISPLAY_ON;
    for (w = 0; w != 8; ) { ++w; sky(w, 0); pal8(w, SHADE); pal_set(7, w, HIDDEN); wait(3); }
    hold(60);
    for (w = 0; w != 240; w++) {                                /* 朝日が昇り、空が明ける（ここは飛ばせない） */
        if (!(w & 3)) sun_at(x, --y);
        if (!(w % 30)) {                                        /* 少しずつ朝の色へ寄せる */
            sky_mix(1 + w / 30, 1); sky(8, 0);
            pal8(8, SHADE); pal_set(7, 8, HIDDEN);
        }
        frame();
    }
    wait(20);
    headline(1, 7);
    hold(200);

    /* ---- 色が戻って、走り出す ---- */
    fill_bkg_rect(1, 0, 18, 3, t);                              /* 見出しの枠を空のタイルに戻す（パレット 7 のままだと、5 人の後ろの色で四角く見える） */
    VBK_REG = VBK_ATTRIBUTES; fill_bkg_rect(1, 0, 18, 3, 0); VBK_REG = VBK_TILES;
    sky_mix(8, 0);                                              /* 見出しを消して、パレット 7 を 5 人に返す */
    for (k = 0; k != BASE_COUNT; k++) {
        for (w = 1; w != 4; w++) { tpal[(rp[k] << 2) + w] = chars[k].pal[w]; tpal[(rh[k] << 2) + w] = chars[k].pal[4 + w]; }
        rfi[k] = 0;
        runner(k, 0, 1);
    }
    play(MUS_EC, MUS_EC, MUS_EEND, 7);
    boom(); shake_t = 16;
    for (w = 0; w != 8; ) { ++w; sky(w, 1); pal8(w, FROM_WHITE); frame(); frame(); }       /* 白く飛んでから、色のついた 5 人が現れる */
    wait(50);
    dx = 0;
    for (w = 0; dx < 176; w++) {                                /* その場で足踏みしてから、右へ走って画面の外へ */
        if (w >= 36) { dx += (w & 1) ? 2 : 1; scroll_x = (uint8_t)(0 - dx); }
        if (!(w & 7) && y > 26) y--;                            /* 朝日はゆっくり昇りながら、左へ流れていく */
        if (!(w % 6)) x--;
        sun_at(x, y);
        frame();
        k = w % 6;                                              /* 1 フレームに 1 人ずつコマを進める。画面が切り替わった直後に描く */
        if (k != 5 && rfi[k] != 255) {
            if ((k << 5) + dx >= 164) {                         /* 右の外へ出た人は消す（背景は 256px で一周するので、残すと左から出てくる） */
                fill_bkg_rect(k << 2, RUN_Y, 4, 4, t);
                VBK_REG = VBK_ATTRIBUTES; fill_bkg_rect(k << 2, RUN_Y, 4, 4, 0); VBK_REG = VBK_TILES;
                rfi[k] = 255;
            } else runner(k, 1, 1);
        }
    }
    fill_bkg_rect(0, RUN_Y, 20, 4, t);                          /* 念のため 5 人がいた列を空に戻して、画面の位置を戻す */
    VBK_REG = VBK_ATTRIBUTES; fill_bkg_rect(0, RUN_Y, 20, 4, 0); VBK_REG = VBK_TILES;
    scroll_x = 0;
    for (w = 0; w != 70; w++) {
        if (!(w & 7) && y > 26) y--;
        if (!(w % 6)) x--;
        sun_at(x, y);
        frame();
    }
    for (w = 8; w; ) { --w; sky(w, 1); pal8(w, FROM_WHITE); sun_tone(w); wait(3); }      /* 朝の光の中へ白く消える */
    HIDE_SPRITES;
    for (k = 0; k != 32; k++) shadow_OAM[k].y = 0;
    CRITICAL { sky_on = 0; LYC_REG = 15; }

    /* ---- 最後の 1 枚絵 ---- */
    show(SC_END);
    pal8(0, FROM_WHITE);
    DISPLAY_ON;
    for (w = 0; w != 8; ) { pal8(++w, FROM_WHITE); wait(4); }
    wait(40);                                                   /* 出た直後の押下で飛ばさない */
    hold(720);
    for (w = 8; w; ) { pal8(--w, FROM_BLACK); wait(4); }
}

/* タイトルで START が押されるまで。intro が 0 なら、文と紹介を飛ばしてタイトルから始める。 */
static void to_title(uint8_t intro) {
    uint8_t skip;
    for (;;) {
        skip = 1;
        if (intro) {
            PLAY_TITLE(0);
            skip = scene_intro();
            if (!skip) skip = scene_roster();
        }
        if (skip) PLAY_TITLE(MUS_LOOP);      /* 飛ばしたら曲もタイトルの頭へ */
        if (scene_title()) return;
        intro = 1;
    }
}

void front_b(uint8_t mode) {
    hud_on = 0;
    HIDE_WIN; HIDE_SPRITES;
    pad_prev = 0xFF;                    /* 入ってきたときに押されていたボタンは、離されるまで数えない */
    if (mode == FRONT_TALK) scene_talk();       /* 会話だけを出して、対戦へ戻る */
    else {
        if (mode == FRONT_ENDING) {
            scene_ending();
            if (unlocked == 2) { unlocked = 1; p1char = BASE_COUNT; }     /* 解放した直後は、選択画面を社長から始める */
        }
        if (mode != FRONT_SELECT) to_title(1);
        while (!scene_select()) to_title(0);
    }
    NR12_REG = 0; NR22_REG = 0; NR42_REG = 0;
    DISPLAY_OFF;
    scroll_x = 0;
    SHOW_SPRITES;
    hud_on = 1;
}
