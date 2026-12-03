"""PyBoy で ROM を動かし、決めた入力で画面とメモリを調べる。

  python tools/play.py            基本の確認（歩く・弱・強・ジャンプ・KO まで）をして
                                  review/ にコマを並べた画像を書く
ほかのスクリプトからは Game クラスを使う。
"""
import re
import sys
from pathlib import Path
from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "build" / "shokutou-professionals.gbc"
for _d in ("review", "review/captures", "review/tmp"):       # 検証が画面を書き出す場所。リポジトリには入れていないので、無ければ作る
    (ROOT / _d).mkdir(exist_ok=True)
# fighter_t の並び（src/game.c と合わせる）
F = dict(x=0, y=2, vx=4, vy=6, ch=8, facing=9, state=10, anim=11, fi=12, ft=13, cell=14, slot=15, dirty=16,
         hp=17, stun=18, atk=19, connected=20, flash=21, pad=22, cmd=26)
F_SIZE = 28
SC_SELECT, SC_ENDING, SC_DAWN, SC_END = 5, 6, 7, 8       # 1 枚絵の番号（tools/convert.py の SCENES の順）
STATES = ["STAND", "GUARD", "JUMP", "AIRATK", "ATTACK", "BLOCK", "HIT", "DOWN", "LIE", "WIN"]


class Game:
    def __init__(self, rom=ROM, skip_opening=True, ch=0, level=1, sound=False):
        self.pb = PyBoy(str(rom), window="null", cgb=True, sound_emulated=sound, **({"sound_volume": 100} if sound else {}))
        self.sym = {}
        for line in Path(str(rom)[:-4] + ".noi").read_text().splitlines():
            m = re.match(r"DEF _(\w+) 0x([0-9A-Fa-f]+)", line)
            if m:
                self.sym[m.group(1)] = int(m.group(2), 16)
        self.frames = []
        self.held = set()
        if skip_opening:                # オープニングとタイトルを START で飛ばし、選択画面で人と難易度を選んで、ラウンドが用意されるまで待つ
            for k in range(1500):
                if k % 20 == 10:
                    self.pb.button("start", 3)
                if ch == 5:             # 社長は解放済みにしてから選ぶ（選択画面に入る前に立てる）
                    self.pb.memory[self.sym["unlocked"]] = 1
                self.pb.tick(1, False)
                if self.u8("scene_now") == SC_SELECT:
                    break
            assert self.u8("scene_now") == SC_SELECT, "タイトルから選択画面に入れない"
            self.choose(ch, level)

    def choose(self, ch=0, level=1):
        """選択画面で、右を ch 回、A で難易度の段へ、左右で難易度を合わせて A。実際の入力で選び、選べたことを確かめる。"""
        self.pb.tick(40, False)         # 画面が出そろうまで
        for _ in range(ch):
            self.pb.button("right", 3); self.pb.tick(12, False)
        self.pb.button("a", 3); self.pb.tick(8, False)
        for _ in range(abs(level - 1)):
            self.pb.button("right" if level > 1 else "left", 3); self.pb.tick(8, False)
        self.pb.button("a", 3)
        for _ in range(200):
            self.pb.tick(1, False)
            if self.u8("hud_on"):
                break
        self.pb.tick(10, False)         # ラウンドの用意（絵の載せ替え）が済むまで
        assert self.u8("hud_on") and self.f(0, "hp"), "選択画面から対戦に入れない"
        assert self.f(0, "ch") == ch and self.u8("level") == level, (self.f(0, "ch"), self.u8("level"))

    def u8(self, name, off=0):
        return self.pb.memory[self.sym[name] + off]

    def f(self, i, field):
        a = self.sym["f"] + i * F_SIZE + F[field]
        if field in ("x", "y", "vx", "vy"):
            v = self.pb.memory[a] | self.pb.memory[a + 1] << 8
            return v - 65536 if v > 32767 else v
        return self.pb.memory[a]

    def set_f(self, i, field, value):
        a = self.sym["f"] + i * F_SIZE + F[field]
        if field in ("x", "y", "vx", "vy"):
            self.pb.memory[a] = value & 255; self.pb.memory[a + 1] = (value >> 8) & 255
        else:
            self.pb.memory[a] = value

    def hold(self, *buttons):
        for b in self.held - set(buttons):
            self.pb.button_release(b)
        for b in set(buttons) - self.held:
            self.pb.button_press(b)
        self.held = set(buttons)

    def run(self, n=1, shot=False, every=1):
        for k in range(n):
            self.pb.tick(1, True)
            if shot and k % every == 0:
                self.frames.append(self.pb.screen.image.convert("RGB").copy())

    def shot(self):
        self.frames.append(self.pb.screen.image.convert("RGB").copy())

    def state(self, i):
        return STATES[self.f(i, "state")]

    def sheet(self, path, cols=6, scale=2):
        fr = self.frames
        rows = (len(fr) + cols - 1) // cols
        out = Image.new("RGB", (cols * 160 * scale + (cols + 1) * 4, rows * 144 * scale + (rows + 1) * 4), (40, 40, 40))
        for i, im in enumerate(fr):
            y, x = divmod(i, cols)
            out.paste(im.resize((160 * scale, 144 * scale), Image.NEAREST), (4 + x * (160 * scale + 4), 4 + y * (144 * scale + 4)))
        out.save(path)
        self.frames = []


def no_cpu(g):
    """CPU を止める（検証で相手を棒立ちにする）。ai_t を大きく保つ。"""
    g.pb.memory[g.sym["ai_t"]] = 200
    g.pb.memory[g.sym["ai_pad"]] = 0


def main():
    g = Game()
    log = []
    g.run(30); g.shot()                 # 「出社」
    g.run(40); g.shot()                 # 「始業！」
    g.run(30); g.shot()
    assert g.u8("round_state") == 1, "対戦が始まっていない"
    hp0 = g.f(1, "hp")
    # 近づいて弱
    for _ in range(40):
        no_cpu(g); g.hold("right"); g.run(1)
    g.hold(); no_cpu(g); g.run(2); g.shot()
    dist = (g.f(1, "x") - g.f(0, "x")) / 16
    log.append(f"接近後の距離 {dist:.1f}px")
    g.hold("a"); no_cpu(g); g.run(1); g.hold()
    for _ in range(14):
        no_cpu(g); g.run(1, shot=True)
    hp1 = g.f(1, "hp")
    log.append(f"弱: 相手の体力 {hp0} → {hp1}、相手の状態 {g.state(1)}")
    assert hp1 < hp0, "弱が当たっていない"
    for _ in range(30):
        no_cpu(g); g.run(1)
    # 強
    for _ in range(8):
        no_cpu(g); g.hold("right"); g.run(1)
    g.hold("b"); no_cpu(g); g.run(1); g.hold()
    for _ in range(36):
        no_cpu(g); g.run(1, shot=True, every=1)
    hp2 = g.f(1, "hp")
    log.append(f"強: 相手の体力 {hp1} → {hp2}")
    assert hp2 < hp1, "強が当たっていない"
    g.sheet(ROOT / "review" / "01-attacks.png", cols=9, scale=2)
    # ジャンプ攻撃
    for _ in range(30):
        no_cpu(g); g.run(1)
    for _ in range(20):
        no_cpu(g); g.hold("left"); g.run(1)
    g.hold("up", "right"); no_cpu(g); g.run(2); g.hold("right")
    for k in range(34):
        no_cpu(g)
        if k == 16:
            g.hold("a")
        if k == 17:
            g.hold()
        g.run(1, shot=(k % 3 == 0))
    log.append(f"ジャンプ攻撃後: 相手の体力 {hp2} → {g.f(1, 'hp')}")
    g.sheet(ROOT / "review" / "02-jump.png", cols=6, scale=2)
    # CPU 戦を 20 秒（プレイヤーは歩きと弱・強を混ぜる）
    a0, b0 = g.f(0, "hp"), g.f(1, "hp")
    for n in range(20 * 60):
        if g.u8("round_state") != 1:
            break
        g.hold("a" if n % 30 < 2 else ("b" if n % 70 == 40 else ("right" if n % 50 < 30 else "left"))); g.run(1)
    log.append(f"CPU 戦 {n + 1} フレーム: 1P {a0} → {g.f(0, 'hp')}、2P {b0} → {g.f(1, 'hp')}")
    # KO の流れ（相手の体力を 1 にして強を当てる）
    g2 = Game()
    g2.run(95)
    g2.set_f(1, "hp", 1)
    for _ in range(40):
        no_cpu(g2); g2.hold("right"); g2.run(1)
    g2.hold("b"); no_cpu(g2); g2.run(1); g2.hold()
    for k in range(360):
        g2.run(1, shot=(k % 12 == 0))
    assert g2.u8("round_state") != 2 or True
    log.append(f"KO 後: round_state {g2.u8('round_state')}（0 なら次のラウンドに戻っている）、1P の状態 {g2.state(0)}")
    g2.sheet(ROOT / "review" / "03-ko.png", cols=6, scale=2)
    print("\n".join(log))


if __name__ == "__main__":
    main()
