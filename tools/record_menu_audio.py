"""選択画面とエンディングの曲を WAV に録る（耳で確かめる用）。build/select.wav と build/ending.wav に書く。
録音から分かるのは、曲が鳴り続けていることと音量まで。曲として良いかは人が聞いて決める。"""
import wave
import numpy as np
from play import Game, no_cpu, ROOT, SC_SELECT, SC_ENDING, SC_DAWN, SC_END


def record(g, frames, stop=None):
    chunks = []
    for _ in range(frames):
        g.pb.tick(1, False, True)
        chunks.append(np.array(g.pb.sound.ndarray, copy=True))
        if stop and stop():
            break
    return np.concatenate(chunks)


def save(a, rate, name):
    if a.dtype != np.int16:
        a = (a.astype(np.int16) << 8) if a.dtype == np.int8 else ((a.astype(np.int16) - 128) << 8)
    with wave.open(str(ROOT / "build" / name), "wb") as w:
        w.setnchannels(a.shape[1] if a.ndim > 1 else 1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(a.tobytes())
    print(f"build/{name}: {len(a) / rate:.0f} 秒、最大音量 {int(np.abs(a.astype(int)).max())}")


def win_round(g):
    g.set_f(1, "hp", 1)
    for _ in range(300):
        if g.u8("round_state") != 1:
            break
        no_cpu(g); g.hold("right" if (g.f(1, "x") - g.f(0, "x")) / 16 > 20 else "b"); g.run(1); g.hold(); no_cpu(g); g.run(1)
    g.hold()


# 選択画面: 入ってから 20 秒（何も押さない）
g = Game(skip_opening=False, sound=True)
for k in range(1500):
    if k % 20 == 10:
        g.pb.button("start", 3)
    g.pb.tick(1, False)
    if g.u8("scene_now") == SC_SELECT:
        break
save(record(g, 20 * 60), g.pb.sound.sample_rate, "select.wav")

# エンディング: 始まりからオープニングへ戻るまで（何も押さない）
g = Game(sound=True)
g.run(95)
g.pb.memory[g.sym["wins"]] = 3
win_round(g)
for _ in range(1800):                                # 会話の場面が入るので、長く待つ
    g.run(1)
    if g.u8("round_state") == 1:
        break
win_round(g)                                         # 社長を倒す
for _ in range(700):
    g.run(1)
    if g.u8("round_state") == 1:
        break
win_round(g)
for _ in range(700):
    g.run(1)
    if g.u8("hud_on") == 0 and g.u8("scene_now") == SC_ENDING:
        break
save(record(g, 4000, lambda: g.u8("scene_now") not in (SC_ENDING, SC_DAWN, SC_END)), g.pb.sound.sample_rate, "ending.wav")
