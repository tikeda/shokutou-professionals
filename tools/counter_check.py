"""法務の必殺技「差し止め」（構えて受け止め、打ち返す）を実際の入力で確かめる。review/09-counter.png を書く。"""
from PIL import Image
from play import Game, no_cpu, ROOT

CH = 4


def start(gap=None):
    g = Game(ch=CH)
    for _ in range(100):
        no_cpu(g); g.run(1)
    assert g.u8("round_state") == 1 and g.f(0, "ch") == CH, "法務を選べない"
    while gap and (g.f(1, "x") - g.f(0, "x")) / 16 > gap:
        step(g, 1, "right")
    return g


def step(g, n, *buttons, shot=False):
    for _ in range(n):
        no_cpu(g); g.hold(*buttons); g.run(1, shot=shot)


def command(g):
    step(g, 3, "down"); step(g, 2, "down", "right"); step(g, 2, "right"); step(g, 1, "right", "a"); step(g, 1)
    assert g.f(0, "atk") == 3 and g.state(0) == "ATTACK", "コマンドで必殺技が出ない"


def enemy_attack(g, heavy):
    """CPU の入力は左右しか差し込めないので、攻撃の出だしの状態を直接書く。"""
    a = 6 if heavy else 5                      # A_HEAVY / A_LIGHT
    g.set_f(1, "state", 4); g.set_f(1, "atk", 1 if heavy else 0); g.set_f(1, "connected", 0)
    g.set_f(1, "anim", 255)                    # 次のフレームでは進まないので、コマは下で進める
    # anim を直接入れる: set_anim は呼べないので、anim・fi・ft を書き、コマは tick で切り替わるのを待つ
    g.set_f(1, "anim", a); g.set_f(1, "fi", 0); g.set_f(1, "ft", 0)


# 1. 構えているところを殴られる → 自分は減らず、相手に打ち返す
for heavy in (0, 1):
    g = start(gap=19)
    me, hp = g.f(0, "hp"), g.f(1, "hp")
    command(g)
    step(g, 6)
    enemy_attack(g, heavy)
    seen = set()
    for k in range(80):
        step(g, 1, shot=(heavy and k % 3 == 0 and k < 48))
        seen.add(g.f(0, "cell"))
    print(f"{'強' if heavy else '弱'}を受けた: 自分 {me} → {g.f(0, 'hp')}、相手 {hp} → {g.f(1, 'hp')}、"
          f"打ち返しのコマ {'あり' if 24 in seen else 'なし'}、相手 {g.state(1)}、終了後の自分 {g.state(0)}")
    assert g.f(0, "hp") == me and g.f(1, "hp") == hp - 11 and 24 in seen and g.state(0) == "STAND"
frames = g.frames[:16]; g.frames = []

# 2. 殴られなければ、打ち返さずに終わる（隙だけが残る）
g = start(gap=40)
command(g)
seen, n = set(), 0
for k in range(90):
    step(g, 1); seen.add(g.f(0, "cell")); n += g.state(0) == "ATTACK"
print(f"空振り: 打ち返しのコマ {'あり' if 24 in seen else 'なし'}、動けない時間 {n} フレーム、終了後 {g.state(0)}")
assert 24 not in seen and g.state(0) == "STAND"

# 3. 構えが終わった後（戻りのコマ）を殴られたら、ふつうに食らう
g = start(gap=19)
me = g.f(0, "hp")
command(g)
step(g, 30)
enemy_attack(g, 0)
step(g, 40)
print(f"戻りを殴られた: 自分 {me} → {g.f(0, 'hp')}")
assert g.f(0, "hp") < me

W = 8
out = Image.new("RGB", (W * 164 + 4, 2 * 148 + 4), (40, 40, 40))
for i, im in enumerate(frames):
    out.paste(im, (4 + (i % W) * 164, 4 + (i // W) * 148))
out.resize((out.width * 2, out.height * 2), Image.NEAREST).save(ROOT / "review" / "09-counter.png")
print("review/09-counter.png")
