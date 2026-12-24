"""The voice, cleaned: fans, hiss, traffic and room noise taken down. The listening is done by GTCRN (Rong Xiaobin, MIT, half a megabyte), which
hears up to 8 kHz; only its judgement of what is noise, at every moment and pitch, is used, laid over the full recording, so nothing is lost on top."""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "gtcrn.onnx")
N, HOP = 512, 256
WIN = np.sqrt(np.hanning(N + 1)[:N]).astype(np.float32)


def stft(x, n, hop, win):
    x = np.pad(x, (n // 2, n // 2 + hop)); k = 1 + (len(x) - n) // hop
    return np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, n)[::hop][:k] * win, axis=1)


def istft(F, n, hop, win, length):
    y = np.fft.irfft(F, n, axis=1) * win; out = np.zeros(hop * (len(F) - 1) + n); w = np.zeros_like(out)
    for i, f in enumerate(y): out[i * hop:i * hop + n] += f; w[i * hop:i * hop + n] += win ** 2
    return (out / np.maximum(w, 1e-3))[n // 2:n // 2 + length]


def judge(x16):
    """How much of each moment and pitch is voice, 0 to 1. x16: mono, 16 kHz."""
    import onnxruntime as ort
    o = ort.SessionOptions(); o.intra_op_num_threads = 1; s = ort.InferenceSession(MODEL, o, providers=["CPUExecutionProvider"])
    F = stft(x16.astype(np.float32), N, HOP, WIN); X = np.stack([F.real, F.imag], -1).astype(np.float32); a, b, c = np.zeros((2, 1, 16, 16, 33), np.float32), np.zeros((2, 3, 1, 1, 16), np.float32), np.zeros((2, 1, 33, 16), np.float32); G = np.empty(F.shape, np.float32)
    for i in range(len(X)):
        y, a, b, c = s.run([], {"mix": X[i][None, :, None, :], "conv_cache": a, "tra_cache": b, "inter_cache": c}); y = y.reshape(-1, 2); G[i] = np.hypot(y[:, 0], y[:, 1]) / (np.abs(F[i]) + 1e-7)
    return np.clip(G, 0, 1)


def clean(x, x16, sr=48000, floor=.09):
    """x: the recording (samples, channels) at 48 kHz; x16: the same in mono at 16 kHz. `floor`: how much of the room is left, so it never sounds cut out."""
    G = judge(x16); G = np.maximum(G[:, :], np.r_[G[:1], G[:-1]] * .72)                          # words end softly
    n, hop = N * 3, HOP * 3; win = np.sqrt(np.hanning(n + 1)[:n]); out = np.zeros_like(x); air = G[:, 150:240].mean(1, keepdims=True)
    for ch in range(x.shape[1]):
        F = stft(x[:, ch], n, hop, win); k = min(len(F), len(G)); M = np.concatenate([G[:k], np.repeat(air[:k], F.shape[1] - G.shape[1], 1)], 1); F = F[:k]
        out[:, ch] = istft(F * (floor + (1 - floor) * M), n, hop, win, len(x))
    return out.astype(np.float32)


def noisy(x, sr=48000):
    """How far the quiet moments are under the loud ones, in dB: under about 38 there is a room to be heard."""
    m = x.mean(1) if x.ndim > 1 else x; k = int(.05 * sr); e = np.array([np.sqrt((m[i:i + k] ** 2).mean() + 1e-12) for i in range(0, max(1, len(m) - k), k)]); e = 20 * np.log10(e + 1e-9)
    return float(np.percentile(e, 90) - np.percentile(e, 8))


def music_under(x, y, sr=48000):
    """Is what was taken out music, not noise? x: before, y: after. A fan or a room holds the same sound, hum and all; the notes of music come and
    go. So: what is left of it once everything steady is taken away, and how much that stands out in single notes. A number, about 7 for noise."""
    r = (x - y).mean(1); n = 4096; h = n // 2
    if len(r) < n * 8: return 0.0
    F = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(r, n)[::h] * np.hanning(n), axis=1))[:, 6:420]; v = np.sqrt((y.mean(1)[: len(F) * h].reshape(len(F), -1) ** 2).mean(1))
    F = F[v <= np.percentile(v, 45)]                                                            # judged where nobody is speaking
    P = np.maximum(F - np.percentile(F, 60, axis=0) * 1.3, 0); return float(np.mean(np.sort(P, 1)[:, -6:].mean(1) / (F.mean(1) + 1e-9)))


def beats(x, sr=48000):
    """(seconds between beats, second of the first one), from where the sound jumps up. None when there is no steady beat."""
    m = x.mean(1) if x.ndim > 1 else x; hop = sr // 100; n = 2048; F = np.log1p(200 * np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.pad(m, (n // 2, n // 2)), n)[::hop] * np.hanning(n), axis=1))[:, 2:340]); o = np.maximum(np.diff(F, axis=0), 0).sum(1); o -= np.convolve(o, np.ones(40) / 40, "same"); o = np.maximum(o, 0)
    if len(o) < 400: return None
    o = np.convolve(o, [.25, .5, .25], "same"); f = np.fft.rfft(o - o.mean(), len(o) * 2); ac = np.fft.irfft(f * np.conj(f))[:len(o)]; ac /= ac[0] + 1e-9; best = max(range(33, 101), key=lambda L: (ac[L] + .5 * ac[2 * L] + .3 * ac[min(4 * L, len(ac) - 1)]) * np.exp(-.5 * (np.log2(L / 52) / .75) ** 2))
    if ac[best] < .08: return None
    T, ph, top = best, 0, -1
    for per in np.arange(best - .8, best + .81, .02):                                           # the exact tempo and where it falls
        k = np.arange(0, len(o) - 1, per)
        for p in np.arange(0, per, 1.0):
            v = np.interp(k + p, np.arange(len(o)), o).mean()
            if v > top: top, T, ph = v, per, p
    return T / 100, ph / 100
