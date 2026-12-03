#ifndef GAME_H
#define GAME_H
#include <stdint.h>

extern uint8_t scroll_x, scroll_y, hud_on;
#define SKY_N 12                    /* 夜明けの空の段数: 見出しの後ろ、4px ずつ 10 段、5 人の後ろ */
extern uint8_t sky_on, sky_i;       /* sky_on が 1 の間、走査線に合わせて背景パレット 0 の 1 色目を sky_cur の色に塗り替える */
extern uint16_t sky_cur[SKY_N];
extern uint8_t p1char, level;       /* 選択画面で決める: 自分のキャラと、難易度（0 やさしい、1 ふつう、2 むずかしい） */

extern uint8_t unlocked;            /* 1: 社長を選べる（AI に勝つと 1 になり、カートリッジに残る）。2: いま解放されたところ */
void save_unlock(void);

void vram_sprite(uint8_t bank, uint8_t first, uint8_t n, const uint8_t *src);
void load_shared(void);
void load_stage(uint8_t i);
void load_scene(uint8_t i, uint16_t *pal);
void patch_tiles(uint8_t g, uint8_t v);
void bg_cell(uint8_t slot, uint8_t ch, uint8_t cell, uint8_t x, uint8_t y, uint8_t palno, uint8_t hairno);
void patch_look(uint8_t g, uint8_t v, uint8_t x, uint8_t y, uint8_t palno, uint16_t *pal);
/* 対戦の外の場面。BOOT: オープニングから。SELECT: 選択画面から（B でタイトルへ戻れる）。ENDING: エンディングの後、オープニングへ */
enum { FRONT_BOOT, FRONT_SELECT, FRONT_ENDING, FRONT_TALK };      /* TALK: 最後の相手の前の会話だけを出して戻る */
void front(uint8_t mode);
void front_b(uint8_t mode);
void game_main(void);

#endif
