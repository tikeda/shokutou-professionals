#!/bin/sh
# 絵の生成 → 検査と変換 → ROM のビルド。
#   ./build.sh          art/ にある絵をそのまま使う
#   ./build.sh --regen  絵をスクリプトから描き直す（art/ の PNG を手で直していた場合は上書きされる）
set -e
cd "$(dirname "$0")"
# 道具の場所。何も指定しなければ、Codex の ModRetro Chromatic プラグインが入れたものを使う。
# 自分で用意した場合は GBDK_HOME（GBDK-2020 を展開したフォルダ）と PYTHON（Pillow・NumPy の入った Python）を指定する。
TC="${CHROMATIC_TOOLCHAIN:-$HOME/Library/Application Support/modretro-chromatic/toolchain/.local}"
PY="${PYTHON:-$TC/pyboy-venv/bin/python}"
GBDK="${GBDK_HOME:-$TC/gbdk}"
LCC="$GBDK/bin/lcc"
ROM=build/shokutou-professionals.gbc

if [ "$1" = "--regen" ]; then
    "$PY" tools/make_stage.py
    "$PY" tools/make_stage2.py
    (cd tools && "$PY" make_fighters.py && "$PY" make_scenes.py && "$PY" make_menu.py)
fi
"$PY" tools/make_music.py
"$PY" tools/convert.py
mkdir -p build/obj
"$LCC" -Wm-yC -Wm-yt0x1B -Wm-yo16 -Wm-ya1 -Wm-yn"SHOKUTOU" -Wl-m -Wl-j -Isrc \
    -o "$ROM" src/main.c src/game.c src/scene.c src/gen/music.c src/gen/music_b1.c src/gen/gfx_scenes.c src/gen/gfx_scenes11.c src/gen/gfx_patch9.c src/gen/gfx_patch10.c src/gen/gfx_patch13.c src/gen/assets_b1.c src/gen/gfx_stage.c src/gen/gfx_f0.c src/gen/gfx_f1.c src/gen/gfx_f2.c src/gen/gfx_f3.c src/gen/gfx_f4.c src/gen/gfx_f5.c
"$GBDK/bin/romusage" "${ROM%.gbc}.map" -g 2>/dev/null | head -20 || true
ls -l "$ROM"
