"""The numbers the programs compute for a picture, for all of MNIST at once on the GPU. Writes out/features.pt for search.py.

    python3 search/features.py          (from the top folder; needs torch with CUDA; MNIST must be in data/, see test.py)
F, Ft: training and test images as they are; P, Pt: the same digits thinned to one-pixel lines and drawn again with the programs' own 2 x 2 pen.
"""
import math, torch, numpy as np
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from test import load, pen
def features(x, n=83, dev='cuda', step=2500, kv=27, ku=14):
    out = []; w = 2 * math.pi / 6048
    v = torch.arange(28, device=dev, dtype=torch.float64)[:, None]; u = v.T
    for s in range(0, len(x), step):
        X = torch.zeros(len(x[s:s + step]), 34, 34, device=dev, dtype=torch.float64); X[:, 3:31, 3:31] = torch.tensor(x[s:s + step].astype(np.float64), device=dev)
        P = lambda dv, du: X[:, 3 + dv:31 + dv, 3 + du:31 + du]
        H = lambda dv, du, sig: sig * (P(dv, du + 1) - P(dv, du - 1)) + P(dv + 1, du) - P(dv - 1, du)
        p = P(0, 0); m = p.sum((1, 2)).clamp(min=1); cv = torch.floor((8 * v * p).sum((1, 2)) / m) - 112; cu = torch.floor((8 * u * p).sum((1, 2)) / m) - 112
        D = {b: torch.stack([-2 * H(0, 0, -sig) * (sig + 1), H(1, 0, sig) - H(-1, 0, sig), H(0, 1, sig) - H(0, -1, sig)], 1) * p[:, None] for b, sig in ((0, 1), (1, -1))}
        F = torch.zeros(len(p), n, device=dev, dtype=torch.float64)
        for k in range(n):
            q, a = divmod(k, 3); b = q & 1; fu, fv = divmod(q >> 1, 3)
            ph = kv * fv * 8 * v + ku * fu * 8 * u; sh = kv * fv * cv + ku * fu * cu
            C = (D[b] * torch.cos(w * ph)).sum((2, 3)) + 1j * (D[b] * torch.sin(w * ph)).sum((2, 3))
            F[:, k] = (C * torch.exp(1j * w * (2016 * a * torch.arange(3, device=dev)[None] - sh[:, None]))).real.sum(1)
        out.append(F)
    return torch.cat(out)
def table(first=11):                                          # weight of byte c for digit d: c ** (first + d), wrapped to 64 bits, over 2 ** 63
    return torch.tensor([[(((c ** (first + d) + 2 ** 63) % 2 ** 64) - 2 ** 63) / 2 ** 63 for d in range(10)] for c in range(256)], dtype=torch.float64)
if __name__ == '__main__':
    (x, y), (xt, yt) = load('train'), load('t10k'); L = lambda v: torch.tensor(v.astype(np.int64)); f = lambda z: features(z).float().cpu()
    torch.save({'F': f(x), 'P': f(pen(x)), 'y': L(y), 'Ft': f(xt), 'Pt': f(pen(xt)), 'yt': L(yt)}, 'out/features.pt')
