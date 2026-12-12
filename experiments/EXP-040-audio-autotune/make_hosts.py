#!/usr/bin/env python3
"""Build 13 NEW 14 s, 48 kHz mono float32 audio hosts for EXP-040 into /tmp/aud_corpus2 (local only, never committed).
Real: user_c, speech_c, bbb_loop. Synthetic (deterministic): flite_kal/awb/rms/slt2, babble, speech_noise, brown, white, music_synth, crowd."""
import os, subprocess
import numpy as np
FS = 48000; OUT = "/tmp/aud_corpus2"; T = 14.0; N = int(T * FS)
os.makedirs(OUT, exist_ok=True)
def ff_load(src, ss, t=T):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(t), "-i", src, "-vn", "-ac", "1", "-ar", str(FS), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)
def save(name, x):
    x = np.asarray(x, dtype=np.float64)[:N]; assert len(x) == N, (name, len(x)); pk = np.max(np.abs(x))
    if pk > 0.9: x = x * 0.9 / pk
    x.astype(np.float32).tofile(os.path.join(OUT, name + ".f32")); print(name, "rms", round(float(np.sqrt(np.mean(x ** 2))), 4))
def tts(text, voice):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"flite=text='{text}':voice={voice}", "-ac", "1", "-ar", str(FS), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    unit = np.concatenate([x, np.zeros(int(0.5 * FS))]); return np.tile(unit, int(np.ceil(N / len(unit))) + 1)[:N]
rng = np.random.default_rng(40); t = np.arange(N) / FS
save("user_c", ff_load("/tmp/corpus/user.mp4", 24.8))
save("speech_c", ff_load("/tmp/corpus/speech_diar.wav", 27.5))
b = ff_load("/tmp/corpus/bbb.mp4", 0, 5.3); save("bbb_loop", np.tile(b, int(np.ceil(N / len(b))) + 1)[:N])
T1 = "In the early morning the market square fills slowly with carts, voices and the smell of coffee, and the old clock above the bakery strikes seven times."
T2 = "Scientists reported that the new measurement agrees with the earlier results, although the uncertainty remains large and further observations will be needed next year."
T3 = "Please remember to bring your documents, a warm jacket and plenty of water, because the trail is long and the weather in the mountains can change quickly."
T4 = "Welcome back to the channel, today we are going to cook a simple dinner with fresh vegetables, a little olive oil and just a pinch of salt and pepper."
f_kal, f_awb, f_rms, f_slt = tts(T1, "kal"), tts(T2, "awb"), tts(T3, "rms"), tts(T4, "slt")
save("flite_kal", f_kal); save("flite_awb", f_awb); save("flite_rms", f_rms); save("flite_slt2", f_slt)
rs = lambda x, s: np.roll(x, int(s * FS))
save("babble", f_kal + rs(f_awb, 1.3) + rs(f_rms, 2.9) + rs(f_slt, 4.1))
def pink(n, seed):
    r = np.random.default_rng(seed).standard_normal(n); X = np.fft.rfft(r); f = np.fft.rfftfreq(n, 1 / FS); X[1:] /= np.sqrt(f[1:]); p = np.fft.irfft(X, n); return p / np.sqrt(np.mean(p ** 2))
sa = ff_load("/tmp/aud_corpus/speech_a.f32".replace(".f32", ".f32"), 0) if False else np.fromfile("/tmp/aud_corpus/speech_a.f32", dtype=np.float32).astype(np.float64)[:N]
save("speech_noise", sa + pink(N, 41) * np.sqrt(np.mean(sa ** 2)) * 10 ** (-10 / 20))
r = rng.standard_normal(N); X = np.fft.rfft(r); f = np.fft.rfftfreq(N, 1 / FS); X[1:] /= f[1:]; br = np.fft.irfft(X, N); br = br / np.sqrt(np.mean(br ** 2)) * 0.07 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.13 * t) ** 2)
save("brown", br)
save("white", rng.standard_normal(N) * 0.06 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.17 * t) ** 2))
ms = np.zeros(N); bpm = 112; beat = 60.0 / bpm; roots = [55.0, 55.0, 43.65, 49.0]
for k in range(int(T / beat) + 1):
    t0 = k * beat; m = (t >= t0) & (t < t0 + beat); tt = t[m] - t0
    ms[m] += 0.5 * np.sin(2 * np.pi * roots[(k // 4) % 4] * tt) * np.exp(-tt / 0.35)                              # bass
    hat = rng.standard_normal(m.sum()) * np.exp(-tt / 0.03); ms[m] += 0.08 * hat                                 # hat
    for j, ff in enumerate((1.0, 1.25, 1.5, 2.0)):                                                             # arpeggio
        mm = (t >= t0 + j * beat / 4) & (t < t0 + beat); q = t[mm] - (t0 + j * beat / 4)
        ms[mm] += 0.12 * np.sin(2 * np.pi * 220 * ff * q) * np.exp(-q / 0.12)
save("music_synth", ms)
env = np.zeros(N); pos = 0
while pos < N:
    ln = int(rng.uniform(0.02, 0.2) * FS); env[pos:pos + ln] = rng.uniform(0.3, 1.0); pos += ln + int(rng.uniform(0.005, 0.05) * FS)
env = np.convolve(env, np.ones(200) / 200, mode="same"); save("crowd", pink(N, 42) * 0.08 * (0.3 + env))
