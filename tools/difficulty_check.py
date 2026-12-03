"""難易度（やさしい・ふつう・むずかしい）で CPU の強さが変わることを確かめる。

同じ入力（歩きと弱・強を決まった間隔で混ぜる）で、難易度ごとに何試合か戦い、30 秒の間に
自分が減らした量と減らされた量、相手がガードした回数を比べる。強さは「受けた量 − 与えた量」で見る。体力は減るたびに戻して、KO で止まらないようにする。
"""
from play import Game

LEVELS = ["やさしい", "ふつう", "むずかしい"]
ROUNDS, FRAMES = 14, 30 * 60
rows = []
for lv in range(3):
    dealt = taken = blocks = 0
    for r in range(ROUNDS):
        g = Game(level=lv)
        g.run(95)
        assert g.u8("round_state") == 1
        # 乱数の種を試合ごとに決める（難易度どうしで同じ種を使う）。起動からの時間で種が決まるままだと、
        # コードの量が変わるたびに結果が変わり、同じ ROM でも実測値を再現できない
        seed = (0x1234 + r * 0x2F5B) & 0xFFFF
        g.pb.memory[g.sym["__rand_seed"]] = seed & 255; g.pb.memory[g.sym["__rand_seed"] + 1] = seed >> 8
        prev = None
        for n in range(FRAMES):
            a, b = g.f(0, "hp"), g.f(1, "hp")
            taken += 64 - a; dealt += 64 - b
            g.set_f(0, "hp", 64); g.set_f(1, "hp", 64)
            st = g.state(1)
            blocks += st == "BLOCK" and prev != "BLOCK"
            prev = st
            g.hold("a" if n % 30 < 2 else ("b" if n % 70 == 40 else ("right" if n % 50 < 30 else "left"))); g.run(1)
    rows.append((dealt / ROUNDS, taken / ROUNDS, blocks / ROUNDS))
    print(f"{LEVELS[lv]}: 30 秒あたり 与えた {rows[-1][0]:.0f}、受けた {rows[-1][1]:.0f}、相手のガード {rows[-1][2]:.1f} 回")
net = [t - d for d, t, _ in rows]              # 受けた量 − 与えた量。大きいほど相手が強い
print("差（受けた − 与えた）:", "、".join(f"{LEVELS[i]} {v:+.0f}" for i, v in enumerate(net)))
assert net[0] < net[1] < net[2], "難易度が上がっても、相手が強くなっていない"
assert rows[0][0] > rows[2][0], "むずかしいのほうが、やさしいより多く与えられている"      # 隣どうしの差は小さく、試合の流れで入れ替わるので比べない
