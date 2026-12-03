/* 対戦の本体。バンク 1 に置き、実行中は常にバンク 1 を見せておく。 */
#pragma bank 1
#include <gb/gb.h>
#include <gb/cgb.h>
#include <rand.h>
#include "gen/assets.h"
#include "gen/music.h"
#include "game.h"

#define SUB 4                 /* 位置と速度は 1/16 px 単位 */
#define GROUND_Y 128          /* 足元の画面 y */
#define STAGE_W 256
#define WALL 14
#define BODY 15               /* 2 人が重ならない最小距離 (px) */
#define BUFFER 8              /* ボタンの先行受付 (フレーム) */
#define CMD_DOWN 16            /* 下を入れてから前を入れるまでの猶予 */
#define CMD_READY 14           /* 下→前を入れてからボタンを押すまでの猶予 */

enum { S_STAND, S_GUARD, S_JUMP, S_AIRATK, S_ATTACK, S_BLOCK, S_HIT, S_DOWN, S_LIE, S_WIN };
enum { R_INTRO, R_FIGHT, R_KO };

typedef struct {
    int16_t x, y, vx, vy;
    uint8_t ch, facing, state, anim, fi, ft, cell, slot, dirty;
    uint8_t hp, stun, atk, connected, flash;
    uint8_t pad, pad_prev, buf, buf_t;
    uint8_t cmd, cmd_t;           /* 必殺技のコマンド: 1 = 下を入れた、2 = 下→前まで入った */
} fighter_t;

/* 飛び道具（伝票）。1 人が続けて投げるのは 3 枚までなので、枠も 3 つ */
#define SHOTS 3
#define SHOT_V 44              /* 進む速さ（1/16 px） */
#define SHOT_LIFE 70
typedef struct { int16_t x; uint8_t y, t, owner, ch, facing, kind; } shot_t;

fighter_t f[2];
shot_t shots[SHOTS];
uint8_t shot_n;                /* 投げた枚数。高さと絵を順に替える */
static const uint8_t shot_h[3] = {18, 24, 12};     /* 足元からの高さ: 胸、顔、ひざ。背の低い相手のガードにも届く高さまで */
uint8_t scroll_x, scroll_y;
uint8_t hitstop, shake, camx, round_state, p1char, p2char = 1, stage = 255;
uint16_t round_t;
uint8_t spark_t, spark_pal, spark_y;
int16_t spark_x;
int16_t hit_x[2];
uint8_t hit_y[2];
int8_t shx, shy;
uint8_t hud_dirty, ai_t, ai_pad;
uint8_t level = 1;
/* 難易度ごとの数字（やさしい、ふつう、むずかしい）。ふつうがこれまでの強さ */
static const uint8_t lv_guard[3] = {50, 110, 180};      /* 攻撃をガードする割合（/256） */
static const uint8_t lv_counter[3] = {20, 50, 90};      /* 構えて受ける割合 */
static const uint8_t lv_hop[3] = {60, 150, 220};        /* 伝票を跳び越える割合 */
static const uint8_t lv_special[3] = {248, 236, 204};   /* 近くで必殺技を出す境目（小さいほどよく出す） */
/* 最後の相手は 2 ラウンド。まず社長と戦う（reveal が 1 のラウンド）。倒すと、倒れた社長の像が乱れて AI が立ち上がり、次のラウンドが AI 戦になる（revealed が 1）。
   戦った社長は AI が写した姿で、AI を止めると本物の社長を選べるようになる */
uint8_t reveal, revealed;
uint8_t wins, boss, boss_t, glitch_t;       /* 勝ち抜いた数。全員に勝つと最後の相手（AI）が出る */
/* AI は全員の技を写して戦う。姿は写した相手のまま、色だけ青白い 1 色調にする */
static const uint16_t ai_pal[8] = {0, 11490, 30570, 32766, 0, 11490, 30570, 32766};
#define BOSS_MORPH 150           /* 姿を替える間隔（フレーム） */
const uint8_t *msg;

/* ---------- 音 ---------- */
uint8_t bt_step, bt_t, bt_on;
uint8_t busy2, busy4;          /* 効果音が矩形波 2 / 雑音を使っている残りフレーム。その間、曲は同じチャンネルを鳴らさない */

static void bgm_start(void) {
    uint8_t k;
    NR30_REG = 0;                                   /* 波形を書く間は止める */
    for (k = 0; k != 16; k++) *((uint8_t *)0xFF30 + k) = bt_wave[k];
    NR30_REG = 0x80; NR32_REG = 0x20;
    bt_step = BT_LEN - 1; bt_t = BT_SPEED - 1; bt_on = 1; busy2 = 0; busy4 = 0;
}

static void bgm_stop(void) { bt_on = 0; NR30_REG = 0; NR22_REG = 0; }

/* 毎フレーム呼ぶ。ヒットストップ中も進める。 */
static void bgm_tick(void) {
    uint8_t n;
    uint16_t fq;
    if (busy2) busy2--;
    if (busy4) busy4--;
    if (!bt_on || ++bt_t < BT_SPEED) return;
    bt_t = 0;
    if (++bt_step == BT_LEN) bt_step = 0;
    n = bt_bass[bt_step];
    if (n > 1) {
        fq = bt_freq[n];
        NR30_REG = 0x80; NR31_REG = 247;        /* 長さ 9/256 秒で切る */ NR32_REG = 0x20; NR33_REG = (uint8_t)fq; NR34_REG = 0xC0 | (uint8_t)(fq >> 8);
    }
    if (!busy2) {
        n = bt_lead[bt_step];
        if (n == 1) NR22_REG = 0;
        else if (n > 1) {
            fq = bt_freq[n];
            NR21_REG = 0x80; NR22_REG = 0x74; NR23_REG = (uint8_t)fq; NR24_REG = 0x80 | (uint8_t)(fq >> 8);
        }
    }
    if (!busy4) {
        n = bt_drum[bt_step];
        if (n == 1) { NR41_REG = 0; NR42_REG = 0x91; NR43_REG = 0x56; NR44_REG = 0x80; }
        else if (n == 2) { NR41_REG = 0; NR42_REG = 0x72; NR43_REG = 0x33; NR44_REG = 0x80; }
        else if (n == 3) { NR41_REG = 0; NR42_REG = 0x31; NR43_REG = 0x11; NR44_REG = 0x80; }
    }
}

static void sfx_swing(void) { busy4 = 10; NR41_REG = 0x30; NR42_REG = 0x61; NR43_REG = 0x22; NR44_REG = 0xC0; }
static void sfx_land(void)  { busy4 = 8; NR41_REG = 0x38; NR42_REG = 0x51; NR43_REG = 0x71; NR44_REG = 0xC0; }
static void sfx_guard(void) { busy2 = 10; NR21_REG = 0x80; NR22_REG = 0xA1; NR23_REG = 0xC0; NR24_REG = 0x87; }
static void sfx_hit(uint8_t heavy) {
    busy4 = heavy ? 18 : 10;
    NR41_REG = 0x00; NR42_REG = heavy ? 0xF3 : 0xC1; NR43_REG = heavy ? 0x63 : 0x51; NR44_REG = 0x80;
    if (heavy) { NR10_REG = 0x7C; NR11_REG = 0x80; NR12_REG = 0xF3; NR13_REG = 0x00; NR14_REG = 0x85; }
}
static void sfx_special(void) { busy4 = 14; NR10_REG = 0x17; NR11_REG = 0x80; NR12_REG = 0xF2; NR13_REG = 0x80; NR14_REG = 0x84;
                                NR41_REG = 0x20; NR42_REG = 0x83; NR43_REG = 0x33; NR44_REG = 0xC0; }
static void sfx_morph(void) { NR10_REG = 0x15; NR11_REG = 0x40; NR12_REG = 0xF1; NR13_REG = 0x00; NR14_REG = 0x87; }
static void sfx_glitch(void) { busy4 = 8; NR41_REG = 0x3A; NR42_REG = 0x51; NR43_REG = 0x13; NR44_REG = 0xC0; }
static void sfx_throw(void) { busy4 = 8; NR41_REG = 0x34; NR42_REG = 0x71; NR43_REG = 0x41; NR44_REG = 0xC0; }
static void sfx_ko(void) { NR10_REG = 0x7F; NR11_REG = 0x80; NR12_REG = 0xF7; NR13_REG = 0xFF; NR14_REG = 0x86; }

/* ---------- アニメーション ---------- */
static void set_anim(fighter_t *p, uint8_t a, uint8_t force) {
    const chardef_t *c = &chars[p->ch];
    uint8_t cell;
    if (p->anim == a && !force) return;
    p->anim = a; p->fi = 0; p->ft = 0;
    cell = c->frames[c->anims[a].start].cell;
    if (cell != p->cell) { p->cell = cell; p->dirty = 1; }
}

/* 1 フレーム進める。ループしないアニメが最後まで行ったら 1 を返す。 */
static uint8_t tick_anim(fighter_t *p) {
    const chardef_t *c = &chars[p->ch];
    const anim_t *an = &c->anims[p->anim];
    uint8_t dur = c->frames[an->start + p->fi].dur, cell;
    if (dur == 255) return 0;
    if (++p->ft < dur) return 0;
    p->ft = 0;
    if (++p->fi >= an->count) {
        if (an->loop) p->fi = 0;
        else { p->fi = an->count - 1; return 1; }
    }
    cell = c->frames[an->start + p->fi].cell;
    if (cell != p->cell) { p->cell = cell; p->dirty = 1; }
    return 0;
}

/* ---------- 1 人分の更新 ---------- */
static void start_attack(fighter_t *p, uint8_t id) {
    p->state = S_ATTACK; p->atk = id; p->connected = 0; p->buf = 0;
    if (id == ATK_SPECIAL) { p->cmd = 0; p->vy = 0; p->stun = 0; set_anim(p, A_SPECIAL, 1); sfx_special(); return; }
    set_anim(p, id == ATK_LIGHT ? A_LIGHT : A_HEAVY, 1);
    sfx_swing();
}

static void set_frame(fighter_t *p, uint8_t fi) {
    const chardef_t *c = &chars[p->ch];
    uint8_t cell = c->frames[c->anims[p->anim].start + fi].cell;
    p->fi = fi; p->ft = 0;
    if (cell != p->cell) { p->cell = cell; p->dirty = 1; }
}

static void spawn_shot(fighter_t *p) {
    uint8_t k;
    shot_t *s;
    for (k = 0; k != SHOTS; k++) if (!shots[k].t) break;
    if (k == SHOTS) return;
    s = &shots[k];
    s->x = p->x + (p->facing ? -(12 << SUB) : (12 << SUB));
    s->y = GROUND_Y - shot_h[shot_n % 3];
    s->t = SHOT_LIFE; s->owner = (p == &f[1]); s->ch = p->ch; s->facing = p->facing; s->kind = shot_n & 1;
    shot_n++;
    sfx_throw();
}

/* 必殺技の動き。from〜to コマ目の間だけ前へ進む。vy があれば from コマ目で跳び、着地で land コマ目へ移る。 */
static void special_move(fighter_t *p) {
    const chardef_t *c = &chars[p->ch];
    const special_t *sp = &c->sp;
    uint8_t fi = p->fi, end;
    if (p->y > 0 || p->vy > 0) {
        p->y += p->vy; p->vy -= c->stats.gravity;
        if (p->y <= 0) { p->y = 0; p->vy = 0; sfx_land(); set_frame(p, sp->land); return; }
    }
    if (fi >= sp->from && fi <= sp->to) { if (p->facing) p->x -= sp->vx; else p->x += sp->vx; }
    end = tick_anim(p);
    if (p->fi != fi) {
        if (sp->rehit) p->connected = 0;          /* コマが変わるたびに当て直せる（連続技） */
        if (p->fi == sp->from) p->vy = sp->vy;
        /* 飛び道具を投げる技: from〜to の 1 つおきのコマに入るたびに 1 枚 */
        if (sp->shot && !end && p->fi >= sp->from && p->fi <= sp->to && !((p->fi - sp->from) & 1)) spawn_shot(p);
    }
    /* 受け止めて返す技: 構えの間に殴られなければ（stun が 0 のまま）、打ち返しのコマへは進まずに終わる */
    if (sp->counter && p->fi != fi && p->fi == sp->land && !p->stun) end = 1;
    if (end) { p->state = S_STAND; set_anim(p, A_IDLE, 1); }
}

/* 相手が攻撃中で近い（後ろを入れていればガードになる）。 */
static uint8_t threat(fighter_t *o, fighter_t *p) {
    int16_t d;
    uint8_t k, oi = (o == &f[1]);
    for (k = 0; k != SHOTS; k++) {            /* 相手の伝票が近づいている */
        if (!shots[k].t || shots[k].owner != oi) continue;
        d = (shots[k].x - p->x) >> SUB;
        if (d < 0) d = -d;
        if (d < 44) return 1;
    }
    if (o->state != S_ATTACK && o->state != S_AIRATK) return 0;
    d = (o->x - p->x) >> SUB;
    if (d < 0) d = -d;
    return d < 56;
}

/* ボタンとコマンドを覚える。ヒットストップ中も呼ぶので、止まっている間の入力を取りこぼさない。 */
static void latch(fighter_t *p) {
    uint8_t pad = p->pad, pressed = pad & ~p->pad_prev & (J_A | J_B);
    p->pad_prev = pad;
    if (pressed) { p->buf = pressed; p->buf_t = BUFFER + 1; }
    /* 下 → 前（斜めを通っても通らなくてもよい） */
    if ((pad & J_DOWN) && !(pad & (J_LEFT | J_RIGHT))) { p->cmd = 1; p->cmd_t = CMD_DOWN + 1; }
    else if (p->cmd == 1 && (pad & (p->facing ? J_LEFT : J_RIGHT))) { p->cmd = 2; p->cmd_t = CMD_READY + 1; }
}

static void update(fighter_t *p, fighter_t *o) {
    const stats_t *st = &chars[p->ch].stats;
    uint8_t pad = p->pad;
    uint8_t fwd, back;
    int8_t dir;
    latch(p);
    if (p->buf_t && --p->buf_t == 0) p->buf = 0;
    if (p->cmd_t && --p->cmd_t == 0) p->cmd = 0;
    switch (p->state) {
    case S_STAND:
    case S_GUARD:
        p->facing = (o->x < p->x);
        dir = p->facing ? -1 : 1;
        fwd = pad & (p->facing ? J_LEFT : J_RIGHT);
        back = pad & (p->facing ? J_RIGHT : J_LEFT);
        if (p->buf && p->cmd == 2) start_attack(p, ATK_SPECIAL);
        else if (p->buf & J_B) start_attack(p, ATK_HEAVY);
        else if (p->buf & J_A) start_attack(p, ATK_LIGHT);
        else if (pad & J_UP) {
            p->state = S_JUMP; p->vy = st->jump_vy;
            p->vx = fwd ? dir * st->jump_vx : (back ? -dir * st->jump_vx : 0);
            set_anim(p, A_JUMP_UP, 1);
        } else if (back && threat(o, p)) {
            p->state = S_GUARD; set_anim(p, A_GUARD, 0);
        } else {
            p->state = S_STAND;
            if (fwd) { p->x += dir * st->walk_f; set_anim(p, A_WALK, 0); }
            else if (back) { p->x -= dir * st->walk_b; set_anim(p, A_WALK, 0); }
            else set_anim(p, A_IDLE, 0);
            tick_anim(p);
        }
        break;
    case S_JUMP:
    case S_AIRATK:
        p->x += p->vx; p->y += p->vy; p->vy -= st->gravity;
        if (p->state == S_JUMP) {
            if (p->buf) {
                p->state = S_AIRATK; p->atk = ATK_JUMP; p->connected = 0; p->buf = 0;
                set_anim(p, A_JUMP_ATK, 1); sfx_swing();
            } else set_anim(p, p->vy > 0 ? A_JUMP_UP : A_JUMP_FALL, 0);
        }
        if (p->y <= 0) { p->y = 0; p->vx = 0; p->state = S_STAND; set_anim(p, A_IDLE, 1); sfx_land(); }
        break;
    case S_ATTACK:
        /* 弱が当たっていれば強でキャンセルできる */
        if (p->atk == ATK_SPECIAL) { special_move(p); break; }
        /* 弱や強が当たっていれば必殺技でキャンセルできる */
        if (p->connected && p->buf && p->cmd == 2) { start_attack(p, ATK_SPECIAL); break; }
        if (p->atk == ATK_LIGHT && p->connected && (p->buf & J_B)) { start_attack(p, ATK_HEAVY); break; }
        if (tick_anim(p)) { p->state = S_STAND; set_anim(p, A_IDLE, 1); }
        break;
    case S_BLOCK:
    case S_HIT:
        p->x += p->vx;
        if (p->vx > 0) p->vx -= (p->vx + 3) >> 2; else p->vx += (3 - p->vx) >> 2;
        tick_anim(p);
        if (--p->stun == 0) { p->state = S_STAND; p->vx = 0; set_anim(p, A_IDLE, 1); }
        break;
    case S_DOWN:
        p->x += p->vx; p->y += p->vy; p->vy -= st->gravity;
        if (p->y <= 0) {
            p->y = 0; p->state = S_LIE; p->stun = 45; set_anim(p, A_LIE, 1);
            if (shake < 5) shake = 5;
            sfx_land();
        }
        break;
    case S_LIE:
        if (p->hp && --p->stun == 0) { p->state = S_STAND; set_anim(p, A_IDLE, 1); }
        break;
    }
}

/* ---------- 当たり判定 ---------- */
static uint8_t overlap(uint8_t i) {
    fighter_t *a = &f[i], *d = &f[i ^ 1];
    const box_t *hb = &chars[a->ch].hit[a->cell], *ub = &chars[d->ch].hurt[d->cell];
    int16_t ax, dx, ay, dy, l, r, t, b;
    if ((a->state != S_ATTACK && a->state != S_AIRATK) || a->connected || !hb->w || !ub->w) return 0;
    ax = (a->x >> SUB) - 16 + (a->facing ? 32 - hb->x - hb->w : hb->x);
    dx = (d->x >> SUB) - 16 + (d->facing ? 32 - ub->x - ub->w : ub->x);
    ay = GROUND_Y - 32 - (a->y >> SUB) + hb->y;
    dy = GROUND_Y - 32 - (d->y >> SUB) + ub->y;
    l = ax > dx ? ax : dx;
    r = (ax + hb->w < dx + ub->w) ? ax + hb->w : dx + ub->w;
    t = ay > dy ? ay : dy;
    b = (ay + hb->h < dy + ub->h) ? ay + hb->h : dy + ub->h;
    if (l >= r || t >= b) return 0;
    hit_x[i] = (l + r) >> 1;
    hit_y[i] = (t + b) >> 1;
    return 1;
}

static void apply_hit(fighter_t *d, const attack_t *at, int8_t dir, int16_t sx, uint8_t sy, uint8_t melee) {
    uint8_t back = d->pad & (d->facing ? J_RIGHT : J_LEFT);
    const special_t *sp = &chars[d->ch].sp;
    spark_x = sx; spark_y = sy; spark_t = 1;
    /* 構えている相手には通らない。殴った場合は打ち返される。伝票は受け止められて消えるだけ */
    if (sp->counter && d->state == S_ATTACK && d->atk == ATK_SPECIAL && d->fi >= sp->from && d->fi <= sp->to) {
        spark_pal = PAL_GUARD; hitstop = 10; d->flash = 3;
        if (melee) { d->stun = 1; d->connected = 0; set_frame(d, sp->land); }
        sfx_guard();
        return;
    }
    if (d->state == S_GUARD || d->state == S_BLOCK || (d->state == S_STAND && back)) {
        d->state = S_BLOCK; d->stun = at->blockstun; d->vx = dir * (at->push >> 1);
        set_anim(d, A_GUARD, 0);
        hitstop = (at->hitstop >> 1) + 1;
        spark_pal = PAL_GUARD;
        if (at->chip && d->hp > at->chip) { d->hp -= at->chip; hud_dirty = 1; }     /* 必殺技はガードの上から少し削る（KO はしない） */
        sfx_guard();
        return;
    }
    spark_pal = PAL_FX;
    d->hp = d->hp > at->damage ? d->hp - at->damage : 0;
    hud_dirty = 1;
    d->flash = 3;
    hitstop = at->hitstop;
    if (at->shake > shake) shake = at->shake;
    sfx_hit(at->shake);
    if (!d->hp) {                     /* KO */
        d->state = S_DOWN; d->vy = 58; d->vx = dir * 36; set_anim(d, A_DOWN, 1);
        hitstop = 26; shake = 16;
        round_state = R_KO; round_t = 0; msg = 0;
        sfx_ko();
    } else if (d->y > 0 || at->down) {    /* 空中で食らうか、ダウンを取る技なら倒れる */
        d->state = S_DOWN; d->vy = 40; d->vx = dir * 28; set_anim(d, A_DOWN, 1);
    } else {
        d->state = S_HIT; d->stun = at->hitstun; d->vx = dir * at->push; set_anim(d, A_HIT, 1);
    }
}

static void melee_hit(uint8_t i) {
    fighter_t *a = &f[i];
    a->connected = 1;
    apply_hit(&f[i ^ 1], &chars[a->ch].attacks[a->atk], a->facing ? -1 : 1, hit_x[i], hit_y[i], 1);
}

/* 伝票を進めて、相手のやられ判定と重なったら当てる。当たるかガードされるか、画面の外へ出たら消える。 */
static void move_shots(void) {
    uint8_t k;
    for (k = 0; k != SHOTS; k++) {
        shot_t *s = &shots[k];
        fighter_t *d;
        const box_t *ub;
        int16_t sx, dx, dy;
        if (!s->t) continue;
        if (s->facing) s->x -= SHOT_V; else s->x += SHOT_V;
        sx = s->x >> SUB;
        if (--s->t == 0 || sx < (int16_t)camx - 8 || sx > (int16_t)camx + 168) { s->t = 0; continue; }
        d = &f[s->owner ^ 1];
        ub = &chars[d->ch].hurt[d->cell];
        if (!ub->w) continue;
        dx = (d->x >> SUB) - 16 + (d->facing ? 32 - ub->x - ub->w : ub->x);
        dy = GROUND_Y - 32 - (d->y >> SUB) + ub->y;
        if (sx + 3 <= dx || sx - 3 >= dx + ub->w || s->y + 4 <= dy || s->y - 4 >= dy + ub->h) continue;
        s->t = 0;
        apply_hit(d, &chars[s->ch].attacks[ATK_SPECIAL], s->facing ? -1 : 1, sx, s->y, 0);
    }
}

static void separate(void) {
    int16_t d = f[1].x - f[0].x, ad, push, dy = f[1].y - f[0].y;
    uint8_t i;
    if (dy < 0) dy = -dy;
    if (dy < (24 << SUB) && f[0].state < S_DOWN && f[1].state < S_DOWN) {
        ad = d < 0 ? -d : d;
        if (ad < (BODY << SUB)) {
            push = ((BODY << SUB) - ad + 1) >> 1;
            if (d >= 0) { f[0].x -= push; f[1].x += push; } else { f[0].x += push; f[1].x -= push; }
        }
    }
    for (i = 0; i != 2; i++) {
        int16_t lo = (camx + 10) << SUB, hi = (camx + 150) << SUB;
        if (lo < (WALL << SUB)) lo = WALL << SUB;
        if (hi > ((STAGE_W - WALL) << SUB)) hi = (STAGE_W - WALL) << SUB;
        if (f[i].x < lo) f[i].x = lo;
        if (f[i].x > hi) f[i].x = hi;
    }
}

static void sim(void) {
    uint8_t h0, h1;
    int16_t target;
    update(&f[0], &f[1]);
    update(&f[1], &f[0]);
    h0 = overlap(0); h1 = overlap(1);
    if (h0) melee_hit(0);
    if (h1) melee_hit(1);
    move_shots();
    separate(); separate();
    target = (((f[0].x >> SUB) + (f[1].x >> SUB)) >> 1) - 80;
    if (target < 0) target = 0;
    if (target > STAGE_W - 160) target = STAGE_W - 160;
    if (target > camx + 2) camx += 2; else if (target < (int16_t)camx - 2) camx -= 2; else camx = target;
}

/* ---------- CPU ---------- */
static void ai(fighter_t *p, fighter_t *o) {
    int16_t d = (o->x - p->x) >> SUB;
    uint8_t r, pad = ai_pad & (J_LEFT | J_RIGHT);
    uint8_t fwd = p->facing ? J_LEFT : J_RIGHT, back = p->facing ? J_RIGHT : J_LEFT;
    if (d < 0) d = -d;
    if (ai_t) { ai_t--; p->pad = pad; ai_pad = pad; return; }
    r = rand(); pad = 0;
    if (threat(o, p) && chars[p->ch].sp.counter && r < lv_counter[level] && p->state == S_STAND) { p->cmd = 2; p->cmd_t = 4; pad = J_A; ai_t = 12; }   /* 構えて受ける */
    else if (threat(o, p) && r < lv_guard[level]) { pad = back; ai_t = 10; }
    else if (chars[p->ch].sp.shot && d > 60 && r >= 170 && p->state == S_STAND) { p->cmd = 2; p->cmd_t = 4; pad = J_A; ai_t = 14; }
    else if (chars[o->ch].sp.shot && o->state == S_ATTACK && o->atk == ATK_SPECIAL && d > 50 && r < lv_hop[level]) { pad = fwd | J_UP; ai_t = 12; }
    else if (d < 64 && !chars[p->ch].sp.shot && !chars[p->ch].sp.counter && r >= lv_special[level] - (boss && !reveal ? 31 : 0) && p->state == S_STAND) { p->cmd = 2; p->cmd_t = 4; pad = J_A; ai_t = 12; }   /* 必殺技 */
    else if (d > 44) {
        if (r < 190) pad = fwd; else if (r < 210) pad = fwd | J_UP;
        ai_t = 10;
    } else if (d > 28) {
        if (r < 80) pad = fwd; else if (r < 140) pad = J_B; else if (r < 170) pad = J_A; else if (r < 205) pad = level == 2 ? fwd : back;     /* むずかしいは下がらずに詰める */
        ai_t = 9;
    } else {
        if (p->state == S_ATTACK && p->connected && level && (r & (level == 2 ? 3 : 1))) pad = J_B;     /* 弱から強へつなぐ */
        else if (r < 115) pad = J_A; else if (r < 170) pad = J_B; else if (r < 205) pad = level == 2 ? J_A : back;
        ai_t = 5;
    }
    if (level == 0) ai_t += 6;                 /* やさしいは判断が遅く、むずかしいは速い */
    else if (level == 2 && ai_t > 4) ai_t -= 3;
    if (boss && !reveal && ai_t > 4) ai_t -= 3;           /* AI は判断が速い */
    p->pad = pad; ai_pad = pad;
}

/* ---------- 描画 ---------- */
static void draw_fighter(uint8_t i) {
    fighter_t *p = &f[i];
    const chardef_t *c = &chars[p->ch];
    uint8_t n = 2 + (i << 3), k, mask, top, flip, tile, col;
    uint8_t gl = (i && boss) ? glitch_t : 0;     /* AI のグリッチ: 上下の段が左右にずれ、交互に消える */
    int16_t left, x;
    uint8_t ytop;
    if (p->dirty) {                 /* 裏の枠に次のコマを送ってから、表示を切り替える */
        p->slot ^= 1;
        vram_sprite(c->bank, (i << 5) | (p->slot << 4), 16, c->cells + ((uint16_t)p->cell << 8));
        if (c->smear[p->cell] != 255)        /* 振りの軌跡は別の絵。体の上に黄色で重ねる */
            vram_sprite(c->bank, SMEAR_TILE + (i << 4), 16, c->cells + ((uint16_t)c->smear[p->cell] << 8));
        p->dirty = 0;
    }
    tile = (i << 5) | (p->slot << 4);
    mask = c->mask[p->cell];
    top = c->top[p->cell];            /* 髪のパレットを使う枠 */
    flip = p->facing ? S_FLIPX : 0;
    left = (p->x >> SUB) - 16 - camx - shx + 8;
    ytop = GROUND_Y - 32 - (p->y >> SUB) - shy + 16;
    for (k = 0; k != 8; k++, n++, tile += 2, mask >>= 1, top >>= 1) {
        col = k & 3;
        if (p->facing) col = 3 - col;
        x = left + (col << 3);
        if (gl) {
            if ((gl & 3) == 3 || ((gl & 1) && (((gl >> 1) ^ (k >> 2)) & 1))) { shadow_OAM[n].y = 0; continue; }
            x += (k & 4) ? 4 : -4;
        }
        if (!(mask & 1) || x <= 0 || x >= 168) { shadow_OAM[n].y = 0; continue; }
        shadow_OAM[n].y = (k & 4) ? ytop + 16 : ytop;
        shadow_OAM[n].x = x;
        shadow_OAM[n].tile = tile;
        shadow_OAM[n].prop = flip | (p->flash ? PAL_WHITE : ((i << 1) | (top & 1)));
    }
    /* 軌跡（最大 4 枠） */
    n = 29 + (i << 2); mask = gl ? 0 : c->smask[p->cell]; tile = SMEAR_TILE + (i << 4); top = 4;
    for (k = 0; k != 8 && top; k++, tile += 2, mask >>= 1) {
        if (!(mask & 1)) continue;
        col = k & 3;
        if (p->facing) col = 3 - col;
        x = left + (col << 3);
        top--;
        if (x <= 0 || x >= 168) { shadow_OAM[n++].y = 0; continue; }
        shadow_OAM[n].y = (k & 4) ? ytop + 16 : ytop;
        shadow_OAM[n].x = x;
        shadow_OAM[n].tile = tile;
        shadow_OAM[n++].prop = flip | PAL_FX;
    }
    while (top--) shadow_OAM[n++].y = 0;
}

static void draw_spark(void) {
    int16_t x = spark_x - camx - shx;
    uint8_t t;
    if (!spark_t || x < 0 || x > 167) { shadow_OAM[0].y = 0; shadow_OAM[1].y = 0; spark_t = 0; return; }
    t = FX_TILE + (spark_t < 4 ? 0 : (spark_t < 8 ? 4 : 8));
    shadow_OAM[0].y = spark_y + 8; shadow_OAM[0].x = x; shadow_OAM[0].tile = t; shadow_OAM[0].prop = spark_pal;
    shadow_OAM[1].y = spark_y + 8; shadow_OAM[1].x = x + 8; shadow_OAM[1].tile = t + 2; shadow_OAM[1].prop = spark_pal;
    if (++spark_t > 11) spark_t = 0;
}

static void draw_shots(void) {
    uint8_t k, n = 26;
    for (k = 0; k != SHOTS; k++, n++) {
        shot_t *s = &shots[k];
        int16_t x = (s->x >> SUB) - camx - shx + 4;
        if (!s->t || x <= 0 || x >= 168) { shadow_OAM[n].y = 0; continue; }
        shadow_OAM[n].y = s->y - shy + 8;                       /* 8x16 の枠の中央に絵がある */
        shadow_OAM[n].x = x;
        shadow_OAM[n].tile = SHOT_TILE + (s->kind << 1);
        shadow_OAM[n].prop = PAL_TEXT | (s->facing ? S_FLIPX : 0) | ((s->t & 4) ? S_FLIPY : 0);     /* ひらひら回る */
    }
}

static void draw_msg(void) {
    uint8_t n = 18, len = 0, x, g;
    const uint8_t *m = msg;
    if (m) {
        while (m[len] != 255) len++;
        x = 89 - len * 9;
        for (; *m != 255; m++, n += 2, x += 18) {
            g = TEXT_TILE + (*m << 2);
            shadow_OAM[n].y = 64; shadow_OAM[n].x = x; shadow_OAM[n].tile = g; shadow_OAM[n].prop = PAL_TEXT | S_BANK;
            shadow_OAM[n + 1].y = 64; shadow_OAM[n + 1].x = x + 8; shadow_OAM[n + 1].tile = g + 2; shadow_OAM[n + 1].prop = PAL_TEXT | S_BANK;
        }
    }
    for (; n != 26; n++) shadow_OAM[n].y = 0;
}

static void draw_bars(void) {
    uint8_t i, k, v, lv;
    for (i = 0; i != 2; i++) {
        v = f[i].hp;
        for (k = 0; k != 8; k++) {
            lv = v > (k << 3) ? v - (k << 3) : 0;
            if (lv > 8) lv = 8;
            set_win_tile_xy(i ? 11 + k : 8 - k, 0, BAR_TILE + lv);
        }
    }
    hud_dirty = 0;
}

/* ---------- 進行 ---------- */
static void reset_round(void) {
    uint8_t i, next;
    reveal = boss && !revealed;
    do { next = rand() % STAGE_COUNT; } while (next == stage);     /* 前のラウンドと違う場所にする */
    stage = next;
    DISPLAY_OFF;
    load_stage(stage);
    for (i = 0; i != 2; i++) {
        fighter_t *p = &f[i];
        p->ch = i ? (boss ? (reveal ? BASE_COUNT : p1char) : p2char) : p1char;        /* AI は自分と同じ姿で戦い始める */
        set_sprite_palette(i << 1, 2, (i && boss && !reveal) ? ai_pal : chars[p->ch].pal);
        set_win_tiles(i ? 19 - NAME_LEN : 1, 1, NAME_LEN, 1, i ? (boss && !reveal ? boss_name : chars[p->ch].name_r) : chars[p->ch].name_l);
        p->x = (i ? 164 : 92) << SUB; p->y = 0; p->vx = 0; p->vy = 0;
        p->facing = i; p->state = S_STAND; p->hp = chars[p->ch].stats.hp;
        p->stun = 0; p->connected = 0; p->flash = 0; p->pad = 0; p->pad_prev = 0; p->buf = 0; p->buf_t = 0; p->cmd = 0; p->cmd_t = 0;
        p->cell = 255; p->anim = 255;
        set_anim(p, A_IDLE, 1);
    }
    camx = 48; hitstop = 0; shake = 0; spark_t = 0; ai_t = 0; ai_pad = 0;
    boss_t = 0; glitch_t = 0;
    for (i = 0; i != SHOTS; i++) shots[i].t = 0;
    shot_n = 0;
    round_state = R_INTRO; round_t = 0; msg = boss ? (reveal ? msg_boss : msg_boss2) : msg_ready;      /* 社長は「最終査定」、AI は「再査定」 */
    if (!bt_on) bgm_start();
    draw_bars();
    draw_fighter(0); draw_fighter(1);
    scroll_x = camx; scroll_y = 0;
    DISPLAY_ON;
}

static void step(void) {
    uint8_t amp, w;
    round_t++;
    if (shake) {
        shake--;
        amp = shake > 8 ? 3 : (shake > 3 ? 2 : 1);
        shx = (shake & 2) ? amp : -amp;
        shy = (shake & 1) ? -amp : 0;       /* 下端の外を見せないよう、縦は上向きだけ */
    } else { shx = 0; shy = 0; }
    if (f[0].flash) f[0].flash--;
    if (f[1].flash) f[1].flash--;
    if (hitstop) {
        if (round_state == R_FIGHT) { f[0].pad = joypad(); latch(&f[0]); }
        hitstop--; return;
    }
    switch (round_state) {
    case R_INTRO:
        tick_anim(&f[0]); tick_anim(&f[1]);
        if (round_t == 50) msg = msg_fight;
        if (round_t == 90) { msg = 0; round_state = R_FIGHT; }
        break;
    case R_FIGHT:
        f[0].pad = joypad();
        if (boss && !reveal) {              /* AI は、立っているときに次の人の姿と技へ切り替わる */
            if (glitch_t) glitch_t--;       /* ときどき像が乱れる。弱るほど増える（見た目だけで、判定は変わらない） */
            else if (rand() < (f[1].hp < 24 ? 12 : 4)) { glitch_t = 6 + (rand() & 7); sfx_glitch(); }
            if (boss_t < BOSS_MORPH) boss_t++;
            else if (f[1].state == S_STAND && f[1].y == 0) {
                boss_t = 0;
                if (++f[1].ch >= BASE_COUNT) f[1].ch = 0;      /* 社長（BASE_COUNT 番）の姿で始まったときも、次は 1 人目へ */
                f[1].cell = 255; f[1].anim = 255; set_anim(&f[1], A_IDLE, 1);
                f[1].flash = 8; sfx_morph();
            }
        }
        ai(&f[1], &f[0]);
        sim();
        break;
    case R_KO:
        f[0].pad = 0; f[1].pad = 0;
        if (boss && !reveal) glitch_t = f[1].hp ? 0 : (8 | (round_t & 7));      /* 倒れた AI は乱れ続ける */
        if (round_t == 40) msg = msg_ko;
        if (reveal && f[0].hp) {            /* 社長を倒した: 勝ちの決めには入らない。倒れた社長の像が乱れ、青白い AI が自分と同じ姿で立ち上がる */
            if (round_t == 110) { msg = 0; bgm_stop(); }
            if (round_t >= 130 && round_t < 230) {
                glitch_t = 4 | (round_t & 3);
                if (!(round_t & 15)) sfx_glitch();
            }
            if (round_t == 230) {
                glitch_t = 0;
                f[1].ch = p1char; f[1].cell = 255; f[1].anim = 255; f[1].state = S_STAND; f[1].y = 0; f[1].vx = 0;
                set_anim(&f[1], A_IDLE, 1);
                set_sprite_palette(2, 2, ai_pal);
                set_win_tiles(19 - NAME_LEN, 1, NAME_LEN, 1, boss_name);
                f[1].flash = 10; shake = 12; sfx_morph();
            }
            if (round_t == 330) { revealed = 1; reset_round(); break; }
            if (round_t < 60 && (round_t & 1)) break;
            sim();
            break;
        }
        if (round_t == 130) {
            w = f[0].hp ? 0 : 1;
            f[w].state = S_WIN; f[w].y = 0; set_anim(&f[w], A_WIN, 1);
            msg = w ? msg_lose : msg_win;
        }
        if (round_t == 330) {               /* 勝てば次の相手へ。全員に勝つと AI、AI に勝つとエンディング。負けたら同じ相手ともう一度 */
            if (f[0].hp) {
                if (boss) { boss = 0; wins = 0; revealed = 0; bgm_stop(); if (!unlocked) save_unlock(); front(FRONT_ENDING); SHOW_WIN; }
                else if (++wins >= (p1char < BASE_COUNT ? BASE_COUNT - 1 : BASE_COUNT)) {            /* 社長は 5 人全員と戦う */
                    boss = 1; bgm_stop(); front(FRONT_TALK); SHOW_WIN;                              /* 最後の相手の前に、屋上で社長と言葉を交わす */
                }
                if (!wins) p2char = p1char ? 0 : 1;          /* エンディングの後は、選び直した人の最初の相手から */
                else if (!boss) do { if (++p2char == BASE_COUNT) p2char = 0; } while (p2char == p1char);
            }
            reset_round(); break;
        }
        if (round_t < 60 && (round_t & 1)) break;       /* KO 直後はスロー */
        sim();
        break;
    }
}

void game_main(void) {
    uint8_t k, pad, sel_t = 255;
    NR52_REG = 0x80; NR50_REG = 0x77; NR51_REG = 0xFF;
    set_sprite_palette(0, 8, obj_palettes);
    VBK_REG = VBK_ATTRIBUTES;                 /* 1P 側のバーは左右反転して中央寄りに残す */
    for (k = 0; k != 8; k++) { set_win_tile_xy(8 - k, 0, HUD_PAL | 0x20); set_win_tile_xy(11 + k, 0, HUD_PAL); }
    VBK_REG = VBK_TILES;
    p1char = 0;
    SHOW_BKG;
    front(FRONT_BOOT);                        /* 選択画面でキャラと強さが決まるまで戻らない */
    SHOW_SPRITES; SHOW_WIN;
    initrand(DIV_REG);
    p2char = p1char ? 0 : 1;                  /* 最初の相手は、自分以外でいちばん前の人 */
    reset_round();
    while (1) {
        vsync();
        pad = joypad();
        /* SELECT を押し続けると（40 フレーム）、選択画面へ戻って最初の相手からやり直す。触れただけでは戻らない（勝ち抜きが消えるため） */
        if (!(pad & J_SELECT)) sel_t = 0;
        else if (sel_t != 255 && ++sel_t == 40) {
            sel_t = 255;                    /* 離すまで、次は数えない */
            bgm_stop();
            front(FRONT_SELECT);
            pad = joypad();
            SHOW_WIN;
            p2char = p1char ? 0 : 1;
            wins = 0; boss = 0; revealed = 0;
            reset_round();
        }
        bgm_tick();
        step();
        draw_fighter(0); draw_fighter(1);
        draw_spark(); draw_msg(); draw_shots();
        if (hud_dirty) draw_bars();
        scroll_x = camx + shx; scroll_y = shy;
    }
}
