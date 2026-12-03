#!/bin/sh
# ビルド済みの ROM を PyBoy のウィンドウで遊ぶ。
# 操作: 矢印キー = 十字キー / A = A（弱）/ S = B（強）/ Backspace = SELECT（選択画面へ戻る）/ Enter = START
cd "$(dirname "$0")"
TC="${CHROMATIC_TOOLCHAIN:-$HOME/Library/Application Support/modretro-chromatic/toolchain/.local}"
exec "${PYTHON:-$TC/pyboy-venv/bin/python}" -m pyboy --cgb -s 4 build/shokutou-professionals.gbc
