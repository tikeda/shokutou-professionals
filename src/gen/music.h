/* tools/make_music.py が生成。手で編集しない。 */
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
#define BT_SPEED 5
#define BT_LEN 128
extern const uint16_t bt_freq[];
extern const uint8_t bt_lead[], bt_bass[], bt_drum[], bt_wave[];
#endif
