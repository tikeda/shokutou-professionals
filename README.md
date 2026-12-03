# Shokutou Professionals (職闘 プロフェッショナルズ)

English | [日本語](README.ja.md)

A fighting game for the Game Boy Color where office workers fight with the strengths of their profession. It was made to be played on real hardware, the [ModRetro Chromatic](https://modretro.com/).

<table>
<tr>
<td><img src="docs/screenshots/01-title.png" width="240" alt="Title screen"></td>
<td><img src="docs/screenshots/03-select.png" width="240" alt="Character select"></td>
<td><img src="docs/screenshots/04-fight.png" width="240" alt="A heavy attack landing"></td>
</tr>
<tr>
<td><img src="docs/screenshots/02-roster.png" width="240" alt="Opening"></td>
<td><img src="docs/screenshots/05-special.png" width="240" alt="Accounting's special move"></td>
<td><img src="docs/screenshots/06-counter.png" width="240" alt="Legal's special move"></td>
</tr>
</table>

## About the game

- **Six fighters, six professions.** You start with five: Sales, Engineer, Designer, Accounting and Legal. They differ in walking speed, weight of their hits and reach, and each has one special move that fits the job. A sixth fighter unlocks when you clear the game.
- **Single-player arcade ladder.** Beat the others one by one, and a final opponent is waiting.
- **Three difficulty levels.** Easy, Normal and Hard.
- **A complete loop.** Opening, title, character select, fights and ending, with music and sound effects.
- **The fighters' looks and moves are the author's own take on each job.** All the art is pixel art drawn by code.

The title is a made-up word: 職 (*shoku*, profession) + 闘 (*tou*, fight).

## Play

Get the ROM from [Releases](https://github.com/tikeda/shokutou-professionals/releases) (`shokutou-professionals.gbc`, 256 KB).

| How | Notes |
|---|---|
| ModRetro Chromatic | Write the ROM to a flashable cartridge. The author flashed it with the ModRetro Chromatic plugin for Codex. Other flashing methods have not been tried |
| Emulator | Any emulator that supports Game Boy Color should work. PyBoy 2.7.0 is the one that was tested |

The game is Game Boy Color only (it does not run on the original Game Boy). The cartridge type is MBC5 + RAM + battery. The only thing it saves is whether the sixth fighter is unlocked.

Builds were played on a real Chromatic during development. Not every build, including the latest one, has been checked on hardware.

## Controls

| Button | In a fight | On the select screen |
|---|---|---|
| Left / Right | Walk. Hold back while the opponent attacks to guard | Choose a fighter, or a difficulty |
| Up | Jump | Go back to choosing a fighter |
| A | Light attack | Confirm (fighter → difficulty → start) |
| B | Heavy attack | Go back one step |
| Down, then forward + A or B | Special move | |
| START | | Start right away |
| Hold SELECT | Return to the select screen (the ladder starts over) | |

A light attack that connects can be chained into a heavy attack with B. A light or heavy attack that connects can be cancelled into the special move.

## Reading the screens

The text in the game is in Japanese. This is all you need to play.

**Select screen**: the six face panels along the bottom are, from left to right:

| Panel | Name on screen | Profession | Style | Special move |
|---|---|---|---|---|
| 1 | 営業 | Sales | All-rounder. Long reach with the briefcase | 飛び込み営業 "Cold Call": charges forward behind the briefcase |
| 2 | エンジニア | Engineer | Slow, but hits hard | 強制再起動 "Force Reboot": crouches, then leaps up with a laptop uppercut |
| 3 | デザイナー | Designer | The fastest. Long kicks | 全ボツ "Total Rejection": a spinning series of kicks that moves forward |
| 4 | 経理 | Accounting | Fights from a distance | 経費精算 "Expense Report": throws three slips at different heights |
| 5 | 法務 | Legal | Takes the hit and returns it | 差し止め "Injunction": braces behind a law book and strikes back when hit |
| 6 | ？ | Locked until you clear the game | | |

The three bars next to the portrait are 速さ (speed), 重さ (power) and 間合い (reach).

The row at the very bottom is the difficulty: やさしい (Easy), ふつう (Normal), むずかしい (Hard).

**In a fight**: 出社 ("clocking in") and 始業！ ("work starts!") open the round. After a KO, 定時退社 ("leaving on time") means you won, and 残業確定 ("overtime it is") means you lost. If you lose, you fight the same opponent again.

## Build it yourself

You need:

- [GBDK-2020](https://github.com/gbdk-2020/gbdk-2020) (tested with 4.5.0)
- Python 3 with the packages in `requirements.txt` (PyBoy, Pillow, NumPy)

```sh
pip install -r requirements.txt
GBDK_HOME=/path/to/gbdk PYTHON=python3 ./build.sh    # → build/shokutou-professionals.gbc
PYTHON=python3 ./play.sh                              # play in PyBoy (arrows / A = light / S = heavy / Enter = START / Backspace = SELECT)
PYTHON=python3 ./check.sh                             # run the 11 input-driven checks
```

If you leave out `GBDK_HOME` and `PYTHON`, the scripts use the toolchain installed by the ModRetro Chromatic plugin for Codex (`~/Library/Application Support/modretro-chromatic/toolchain/.local`). That is how the author builds. Building with a separately installed GBDK and Python has not been tried. The tested environment is macOS.

`./build.sh` checks the art before it builds. It stops if the art goes over what the Game Boy Color allows: colours per tile, number of tiles, or sprites on one scanline.

`./build.sh --regen` redraws the art from the scripts. Redrawing the logo and headings needs Noto Sans JP Black and Bold, which are not included (put them in `~/Library/Fonts` or `build/fonts`).

## What is in this repository

| Path | Contents |
|---|---|
| `src/` | The game, in C. `src/gen/` is generated from the art and music |
| `art/` | Art (PNG) and data such as hitboxes, frame timing and palettes (JSON) |
| `tools/` | Scripts that draw the art and write the music, the converter, and the emulator checks |
| `docs/notes.md` | Notes on how the screens, moves and effects work (in Japanese) |

## How it was made

The code, art, music and text were made by the author in conversation with Claude Code: lay out a few options as images, pick one, then build it out. The art was not drawn pixel by pixel by hand. It comes from programs written to draw it. The compiler and emulator are the ones installed by the ModRetro Chromatic plugin for Codex.

## License

- Code: [MIT License](LICENSE)
- Art, music, text and the ROM: [CC BY-NC 4.0](LICENSE-ASSETS.md). You may use them for non-commercial purposes if you credit the author
- The bundled fonts (Misaki, PixelMplus) keep their own terms. See [LICENSE-ASSETS.md](LICENSE-ASSETS.md) (in Japanese)
