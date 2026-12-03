/* tools/convert.py が生成。手で編集しない。 */
#ifndef ASSETS_H
#define ASSETS_H
#include <stdint.h>
typedef struct { uint8_t cell, dur; } frame_t;
typedef struct { uint8_t start, count, loop; } anim_t;
typedef struct { uint8_t x, y, w, h; } box_t;
typedef struct { uint8_t damage, hitstop, hitstun, blockstun, push, shake, down, chip; } attack_t;
typedef struct { uint8_t from, to, land, vx, vy, rehit, shot, counter; } special_t;
typedef struct { uint8_t hp, walk_f, walk_b, jump_vy, jump_vx, gravity; } stats_t;
typedef struct {
    const frame_t *frames; const anim_t *anims; const box_t *hurt; const box_t *hit;
    const uint8_t *mask; const uint8_t *top; const uint8_t *smear; const uint8_t *smask; const attack_t *attacks; stats_t stats; special_t sp; const uint8_t *cells; uint8_t bank;
    uint16_t pal[8]; uint8_t name_l[5], name_r[5];
} chardef_t;
#define CHAR_COUNT 6
#define BASE_COUNT 5          /* 最初から選べる人数。chars[BASE_COUNT] は社長 */
#define NAME_LEN 5
enum { A_IDLE, A_WALK, A_JUMP_UP, A_JUMP_FALL, A_JUMP_ATK, A_LIGHT, A_HEAVY, A_GUARD, A_HIT, A_DOWN, A_LIE, A_WIN, A_SPECIAL, A_COUNT };
enum { ATK_LIGHT, ATK_HEAVY, ATK_JUMP, ATK_SPECIAL };
typedef struct { const uint8_t *tiles; uint8_t ntiles; const uint8_t *map; const uint8_t *attr; const uint16_t *pal; } stage_t;
#define GFX_BANK 2
#define SCENE_BANK 8
#define SHARED_TILE_COUNT 32
#define STAGE_COUNT 3
#define ROSTER_PAGES 3       /* 出勤者の紹介の画面数。その次がタイトル */
enum { SC_INTRO, SC_ROSTER, SC_ROSTER2, SC_ROSTER3, SC_TITLE, SC_SELECT, SC_ENDING, SC_DAWN, SC_END };
/* 場面の途中で貼り替える絵。選ばれた 1 つぶんだけを VRAM の 2 枚目へ送る */
typedef struct { const uint8_t *tiles; const uint8_t *attr; const uint16_t *pal; uint8_t bank, slot, w, h; } patch_t;
enum { PT_PORTRAIT, PT_INFO, PT_SP, PT_FACE6, PT_LINE, PT_TALK, PT_HEAD };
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
#define FX_TILE_COUNT 12
#define SHOT_TILE 76        /* 飛び道具: 8x16 が 2 種（レシート、封筒） */
#define SHOT_TILE_COUNT 4
#define SMEAR_TILE 80       /* 振りの軌跡: 1 人 16 枚 */
#define TEXT_TILE 0            /* 文字は VRAM の 2 枚目（OBJ の属性で S_BANK を立てる） */
#define TEXT_TILE_COUNT 64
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
extern const uint8_t msg_ready[];
extern const uint8_t msg_fight[];
extern const uint8_t msg_ko[];
extern const uint8_t msg_win[];
extern const uint8_t msg_lose[];
extern const uint8_t msg_boss[];
extern const uint8_t msg_boss2[];
#endif
