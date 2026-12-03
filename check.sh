#!/bin/sh
# ビルド済みの ROM に、実際の入力を入れる検証をまとめて走らせる。1 本でも落ちたら 1 を返す。
# 検証は、要所のコマを並べた画像を review/ に書き出す（review/ はリポジトリに入れていない）。
cd "$(dirname "$0")/tools"
TC="${CHROMATIC_TOOLCHAIN:-$HOME/Library/Application Support/modretro-chromatic/toolchain/.local}"
PY="${PYTHON:-$TC/pyboy-venv/bin/python}"
fail=0
for t in play shot_check special_check counter_check opening_capture boss_check president_check unlock_check ending_check difficulty_check reveal_check; do
    if "$PY" "$t.py" > "../build/check-$t.log" 2>&1; then echo "$t: 通過"; else echo "$t: 失敗（build/check-$t.log）"; fail=1; fi
done
exit $fail
