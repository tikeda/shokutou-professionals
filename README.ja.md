# 職闘 プロフェッショナルズ

[English](README.md) | 日本語

職種ごとの持ち味で戦う、ゲームボーイカラー用の対戦格闘ゲームです。[ModRetro Chromatic](https://modretro.com/) の実機で遊ぶために作りました。

<table>
<tr>
<td><img src="docs/screenshots/01-title.png" width="240" alt="タイトル"></td>
<td><img src="docs/screenshots/03-select.png" width="240" alt="選択画面"></td>
<td><img src="docs/screenshots/04-fight.png" width="240" alt="対戦"></td>
</tr>
<tr>
<td><img src="docs/screenshots/02-roster.png" width="240" alt="オープニング"></td>
<td><img src="docs/screenshots/05-special.png" width="240" alt="経理の必殺技"></td>
<td><img src="docs/screenshots/06-counter.png" width="240" alt="法務の必殺技"></td>
</tr>
</table>

## どんなゲームか

- **職種の違う 6 人。** 最初に選べるのは、営業、エンジニア、デザイナー、経理、法務の 5 人です。歩く速さ、技の重さ、届く距離がそれぞれ違い、職種らしい必殺技を 1 つ持ちます。6 人目は、クリアすると選べるようになります。
- **1 人用の勝ち抜き戦。** 相手を順に倒していくと、最後の相手が待っています。
- **難易度は 3 段階。** やさしい、ふつう、むずかしい。
- **オープニングからエンディングまで。** タイトル、選択画面、対戦、エンディングと、曲と効果音が入っています。
- **人物の見た目と技は、作者の勝手な見立てです。** 絵はすべて、プログラムで描いたドット絵です。

## 遊ぶ

ROM は [Releases](https://github.com/tikeda/shokutou-professionals/releases) に置いています（`shokutou-professionals.gbc`、256KB）。

| 遊び方 | 説明 |
|---|---|
| ModRetro Chromatic | 書き込めるカートリッジに ROM を入れて遊びます。作者は Codex の ModRetro Chromatic プラグインで書き込みました。ほかの書き込み方は確かめていません |
| エミュレーター | ゲームボーイカラーに対応したもので動きます。確かめたのは PyBoy 2.7.0 です |

ゲームボーイカラー専用です（初代ゲームボーイでは動きません）。カートリッジの種類は MBC5＋RAM＋電池で、6 人目を解放した記録だけをセーブします。

実機では、開発の途中のビルドで遊んで確かめています。最新のビルドを毎回実機で確かめているわけではありません。

## 操作

| ボタン | 対戦中 | 選択画面 |
|---|---|---|
| 十字キー左右 | 歩く。相手の攻撃中に後ろを入れるとガード | 人を選ぶ、難易度を選ぶ |
| 十字キー上 | ジャンプ | 人を選ぶ段へ戻る |
| A | 弱攻撃 | 決定（人 → 難易度 → 開始） |
| B | 強攻撃 | 1 つ戻る |
| 下 → 前 ＋ A か B | 必殺技 | |
| START | | そのまま始める |
| SELECT を長押し | 選択画面へ戻る（勝ち抜きは最初から） | |

弱が当たったら B で強につながります。弱や強が当たっていれば、必殺技にもつながります。

## 登場する人

| 職種 | 持ち味 | 必殺技 |
|---|---|---|
| 営業 | 標準型。鞄のリーチ | 飛び込み営業: 鞄を構えて突進する |
| エンジニア | 足は遅いが、一撃が重い | 強制再起動: 沈んでから、ノート PC を突き上げて跳ぶ |
| デザイナー | いちばん速い。蹴りが長い | 全ボツ: 回りながら進む連続蹴り |
| 経理 | 離れて戦う | 経費精算: 伝票を 3 枚、高さを変えて投げる |
| 法務 | 受け止めて返す | 差し止め: 法令集を構え、殴られると打ち返す |

## 自分でビルドする

用意するものは次の 2 つです。

- [GBDK-2020](https://github.com/gbdk-2020/gbdk-2020)（4.5.0 で確かめています）
- Python 3 と、`requirements.txt` のパッケージ（PyBoy、Pillow、NumPy）

```sh
pip install -r requirements.txt
GBDK_HOME=/path/to/gbdk PYTHON=python3 ./build.sh    # → build/shokutou-professionals.gbc
PYTHON=python3 ./play.sh                              # PyBoy で遊ぶ（矢印 / A = 弱 / S = 強 / Enter = START / Backspace = SELECT）
PYTHON=python3 ./check.sh                             # 実際の入力を入れる検証を 11 本走らせる
```

`GBDK_HOME` と `PYTHON` を省くと、Codex の ModRetro Chromatic プラグインが入れた道具（`~/Library/Application Support/modretro-chromatic/toolchain/.local`）を使います。作者はこの形でビルドしていて、自分で用意した GBDK と Python での手順は確かめていません。確かめた環境は macOS です。

`./build.sh` は、ビルドの前に絵を検査します。色数、タイルの枚数、同じ走査線に並ぶ OBJ の数がゲームボーイカラーの枠を超えると、そこで止まります。

`./build.sh --regen` は、絵をスクリプトから描き直します。見出しとロゴを作り直すには Noto Sans JP の Black と Bold が要ります（同梱していません。`~/Library/Fonts` か `build/fonts` に置きます）。

## リポジトリの中身

| 場所 | 内容 |
|---|---|
| `src/` | ゲームのプログラム（C）。`src/gen/` は絵と曲から変換した生成物 |
| `art/` | 絵（PNG）と、判定・コマの長さ・パレットなどのデータ（JSON） |
| `tools/` | 絵と曲を作るスクリプト、変換、エミュレーターでの検証 |
| `docs/notes.md` | 画面・技・演出の仕組みのメモ |

## 作り方について

プログラム、絵、曲、文章は、作者が Claude Code と対話しながら作りました。絵は 1 ドットずつ手で描いたものではなく、絵を描くプログラムを書いて作っています。案を画像で並べ、選び、作り込む、という進め方です。コンパイラとエミュレーターは、Codex の ModRetro Chromatic プラグインが入れたものを使っています。

## ライセンス

- プログラム: [MIT License](LICENSE)
- 絵・曲・文章・ROM: [CC BY-NC 4.0](LICENSE-ASSETS.md)（作者名を示せば、営利を目的としない範囲で使えます）
- 同梱している書体（美咲フォント、PixelMplus）は、それぞれの条件に従います。[LICENSE-ASSETS.md](LICENSE-ASSETS.md) にまとめています
