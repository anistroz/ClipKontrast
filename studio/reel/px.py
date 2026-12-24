"""Whole-picture arithmetic, done a few rows at a time by OpenCV. A 1080x1920 picture in floats is 24 MB: worked on whole, every step waits
for memory. In strips of 32 rows each step stays in the processor's own cache, and nothing about the result changes: about four times faster."""
import cv2, numpy as np
H, W, N = 1920, 1080, 32


def rows(fn, h=H, ch=3):
    """A picture made strip by strip: fn is given a slice of rows and returns those rows."""
    out = np.empty((h, W, ch) if ch > 1 else (h, W), np.float32)
    for a in range(0, h, N): r = slice(a, min(h, a + N)); out[r] = fn(r)
    return out


def c3(v): v = v if v.ndim == 2 else v[..., 0]; return cv2.merge((v, v, v))
def four(c): return tuple(float(v) for v in c) + (0.0,)


def mu(x, *by):
    """x times each of: a number, a colour (three numbers), a one-channel map. x is written over: hand it a fresh one."""
    for b in by:
        if np.ndim(b) == 0: cv2.multiply(x, (float(b),) * 4, x)
        elif np.ndim(b) == 1: cv2.multiply(x, four(b), x)
        else: cv2.multiply(x, b if b.ndim == 3 and b.shape[2] == 3 else c3(b), x)
    return x


def curve(x, k=.72):
    """The house contrast curve. Below the middle it is x(2kx + 1 - k), which is the smaller of the two there and the larger above: so a minimum."""
    x = cv2.min(cv2.max(cv2.multiply(x, (1 / 255,) * 4), (0.0,) * 4), (1.0,) * 4); q = cv2.add(cv2.multiply(x, (2 * k,) * 4), (1 - k,) * 4); cv2.multiply(q, x, q); q = cv2.min(q, x); return cv2.multiply(q, (255.0,) * 4, q)


def sat(x, s):
    l = np.float32([.299, .587, .114]); return cv2.transform(x, np.eye(3, dtype=np.float32) * s + l[None] * (1 - s))


def mean(x): return cv2.transform(x, np.full((1, 3), 1 / 3, np.float32))                         # one channel
def ov(im, m, p, k=1.0):
    """The person p (already times their outline) over im."""
    q = cv2.multiply(im, c3((1 - m) * np.float32(k))); return cv2.add(q, p, q)


def rim(m, sig):
    """The light that catches the outline: what a soft copy of the outline doesn't cover."""
    q = cv2.resize(m, (W // 4, m.shape[0] // 4), interpolation=cv2.INTER_AREA); return cv2.max(cv2.subtract(m, cv2.resize(cv2.GaussianBlur(q, (0, 0), sig / 4), (W, m.shape[0]))), 0.0)


def u8(im): return cv2.add(im, (0.0,) * 4, dtype=cv2.CV_8U)                                      # rounded and held to 0..255
