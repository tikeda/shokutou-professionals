"""対戦中の音を WAV に録る（耳で確かめる用）。build/battle.wav に書く。"""
import sys
import wave
import numpy as np
from pyboy import PyBoy
from play import ROM, ROOT

secs = int(sys.argv[1]) if len(sys.argv) > 1 else 30
pb = PyBoy(str(ROM), window="null", cgb=True, sound_emulated=True, sound_volume=100)
for k in range(400):                    # タイトルを START で飛ばす
    if k % 20 == 10:
        pb.button("start", 3)
    pb.tick(1, False, True)
chunks = []
for k in range(secs * 60):
    if k % 90 == 30:
        pb.button("a", 2)
    if k % 90 == 60:
        pb.button("b", 2)
    pb.tick(1, False, True)
    chunks.append(np.array(pb.sound.ndarray, copy=True))
a = np.concatenate(chunks)
print("sample_rate", pb.sound.sample_rate, a.shape, a.dtype, int(np.abs(a.astype(int)).max()))
if a.dtype != np.int16:
    a = (a.astype(np.int16) << 8) if a.dtype == np.int8 else ((a.astype(np.int16) - 128) << 8)
with wave.open(str(ROOT / "build" / "battle.wav"), "wb") as w:
    w.setnchannels(a.shape[1] if a.ndim > 1 else 1); w.setsampwidth(2); w.setframerate(pb.sound.sample_rate)
    w.writeframes(a.tobytes())
print("build/battle.wav")
