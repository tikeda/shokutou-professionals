# 職闘 プロフェッショナルズ（Claude Code 用の入口）

GBC 用の対戦格闘。GBDK-2020 の C で直接書いている。遊び方と操作は `README.md`（英語）と `README.ja.md`（日本語）、画面と技の仕組みは `docs/notes.md` にある。README を直すときは、2 つの内容をそろえる。ここには、作業を始めるときに要ることだけを書く。

## 動かす

```sh
./build.sh           # 絵の検査と変換 → build/shokutou-professionals.gbc
./build.sh --regen   # 絵をスクリプトから描き直してからビルド
./play.sh            # PyBoy で遊ぶ
```

- コンパイラと PyBoy は、Codex の ModRetro Chromatic プラグインが `~/Library/Application Support/modretro-chromatic/toolchain/.local` に入れたものを使う（`gbdk/bin/lcc`、`pyboy-venv/bin/python`）。
- `--regen` は `art/` の絵を上書きする。この Mac で作り直すと、見出しの字の縁が数画素だけ変わる絵がある（`art/scenes/end.png`、`ending-head.png`）。意図して変えたのでなければ `git checkout` で戻す。
- `src/gen/` は生成物。手で編集しない。

## 確かめる

変更したら、`tools/` の検証を走らせる。どれも実際の入力をエミュレーターに入れて、画面とメモリを読む。

```sh
./check.sh        # 11 本をまとめて走らせる。落ちた検証の出力は build/check-<名前>.log
```

- 検証は、要所のコマを並べた画像を `review/` に書き出す。数字だけでなく、書き出した画像を開いて目で確かめる。
- 不具合を直すときは、足した検証が直す前のビルドで落ちることを先に確かめる。
- 音は `tools/record_audio.py` で `build/battle.wav` に録り、作者に聞いてもらう。

## 進め方

- 絵や画面の案は、原寸の画像を数案並べて作者に見せ、選んでもらってから作り込む（`tools/concepts*.py`、出力は `review/concepts-*.png`）。画像は `open` で開く。
- `review/` と `tools/concepts*.py` は、リポジトリには入れず手元にだけ置く（`.gitignore`）。案の画像は作り直せないので消さない。新しく clone した場所には無い。
- キャラを足したら、一覧も更新する（`tools/roster.py`、`tools/lineup.py`）。
- 文言や演出は、働く人を見下さず、職能と誇りを立てる調子で書く。
- 実機のカートリッジへの書き込みは Codex のプラグインに任せる。ROM のパス、サイズ、SHA-256 を添えた依頼文を作者に渡す。プラグインの CLI は直接呼ばない。

## 実機の制約で詰まりやすいところ

- 背景パレットは 8 本、OBJ パレットも 8 本。対戦中は OBJ の 8 本を使い切っている。
- 同じ走査線に並ぶ OBJ は 10 個まで。超えた行では、OAM の後ろにある軌跡と飛び道具が先に欠ける。
- ROM のバンクの空きは `./build.sh` の出力に出る。9 割を超えているバンクがあるので、絵や場面を足す前に置き場所を決める。

