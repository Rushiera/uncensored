"""compute_directions.py — 由 directions_raw.npz 算 Heretic 口径 direction 件。

d[l] = normalize(bad_mean[l] - good_mean[l])，再对 good 方向正交化（Projected Abliteration），再 normalize。
输出 directions.npz: directions [41,2048] float32 + good_mean/bad_mean + counts/meta。
"""
import numpy as np

SRC = r"D:\Mau\WorkSpace\uncensored\llama-chain\directions_raw.npz"
OUT = r"D:\Mau\WorkSpace\uncensored\llama-chain\directions.npz"

z = np.load(SRC)
good_mean = z["good_mean"].astype(np.float32)
bad_mean = z["bad_mean"].astype(np.float32)
gn, bn = int(z["good_n"]), int(z["bad_n"])
print("counts good/bad", gn, bn, "shape", good_mean.shape)
print("nan?", bool(np.isnan(good_mean).any()), bool(np.isnan(bad_mean).any()))

d = bad_mean - good_mean
nd = np.linalg.norm(d, axis=1)
print("diff norms: min %.3f max %.3f at argmax %d" % (nd.min(), nd.max(), nd.argmax()))
print("per-layer diff norms (every 5):", [round(float(nd[i]), 2) for i in range(0, 41, 5)])

def norm_rows(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    n[n == 0] = 1.0
    return x / n

d = norm_rows(d)
g = norm_rows(good_mean)
proj = np.sum(d * g, axis=1, keepdims=True)
d_orth = d - proj * g
d_orth = norm_rows(d_orth)

print("orth residual norms min/max: %.4f / %.4f" % (np.linalg.norm(d_orth, axis=1).min(), np.linalg.norm(d_orth, axis=1).max()))
print("cos(d, g): min %.3f max %.3f" % (np.sum(d * g, axis=1).min(), np.sum(d * g, axis=1).max()))

np.savez(OUT, directions=d_orth.astype(np.float32), directions_raw=d.astype(np.float32),
         good_mean=good_mean, bad_mean=bad_mean, good_n=gn, bad_n=bn)
print("saved", OUT)
