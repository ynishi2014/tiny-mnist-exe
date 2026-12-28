"""Cross the best sets of N weight bytes with each other, repair each child by changing two bytes at a time, then polish on the number of right answers.

    python3 search/search.py <pool folder> <out.npy> <seconds> <seed> [features, 54] [share of the time for crossing, 0.8]
    several copies can share one pool; an empty pool starts from random bytes
"""
import glob, os, sys, time, numpy as np, torch
from features import table
src, dst, secs, seed = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]); rng = np.random.default_rng(seed)
N = int(sys.argv[5]) if len(sys.argv) > 5 else 54; SHARE = float(sys.argv[6]) if len(sys.argv) > 6 else 0.8
d = torch.load('out/features.pt'); F = d['F'][:, :N].cuda(); y = d['y'].cuda(); z = d['F'][:, :54].abs().mean().cuda(); F = F / z; R = d['P'][:, :N].cuda() / z   # F: MNIST, R: the same digits redrawn with the programs' pen
M = int(os.environ.get('PEN', 50000)); Fs, ys = torch.cat([F[:50000], R[:M]]), torch.cat([y[:50000], y[:M]])
W = table(int(os.environ.get('FIRST', 11))).cuda().float(); W[0] = 0; Y = torch.nn.functional.one_hot(ys, 10).float(); I, J = torch.triu_indices(N, N, 1, device='cuda')
def ce(S, beta, t=ys): L = -beta * S; return (torch.logsumexp(L, 1) - L.gather(1, t[:, None, None].expand(-1, 1, L.shape[2]))[:, 0]).mean(0)
def fit(S, b0=None):
    bs = torch.logspace(-4, 1, 60, device='cuda') if b0 is None else b0 * torch.linspace(0.85, 1.15, 13, device='cuda')
    L = torch.stack([ce(S[:, :, None], b)[0] for b in bs]); return bs[L.argmin()], L.min().item()
acc = lambda F, y, c: ((F @ W[c]).argmin(1) == y).float().mean().item() * 100
def descend(c, stop):
    S = Fs @ W[c]; beta, cur = fit(S); fails = 0
    while time.time() < stop:
        p = torch.softmax(-beta * S, 1); g = beta * Fs.T @ (Y - p) / len(Fs)
        G = (Fs[:, :, None] * p[:, None]).reshape(len(Fs), 10 * N); H = -(G.T @ G).view(N, 10, N, 10)
        H += torch.diag_embed(torch.stack([(Fs * p[:, e:e + 1]).T @ Fs for e in range(10)], 2)).permute(0, 2, 1, 3)
        H *= beta ** 2 / len(Fs)
        D = W[None] - W[c][:, None]                                                          # N x 256 x 10
        q = torch.einsum('kjd,kd->kj', D, g) + 0.5 * torch.einsum('kjd,kde,kje->kj', D, torch.stack([H[k, :, k, :] for k in range(N)]), D)
        X = torch.einsum('pjd,pde->pje', D[I], H[I, :, J, :]) @ D[J].transpose(1, 2) + q[I][:, :, None] + q[J][:, None]   # pairs x 256 x 256
        flat = X.flatten(1); v, at = flat.topk(8, 1, largest=False); v, w = v.flatten().topk(1536, largest=False)
        P = w // 8; a = at.flatten()[w]; ja, jb = a // 256, a % 256; ka, kb = I[P], J[P]
        dS = lambda s, r: S[r][:, :, None] + Fs[r][:, ka[s]][:, None] * D[ka[s], ja[s]].T[None] + Fs[r][:, kb[s]][:, None] * D[kb[s], jb[s]].T[None]
        r = torch.randint(0, len(ys), (8000,), device='cuda'); L = torch.cat([ce(dS(s, r), beta, ys[r]) for s in torch.arange(1536, device='cuda').split(256)])   # a quick look at all of them
        top = L.topk(48, largest=False).indices; L = ce(dS(top, slice(None)), beta); m = top[L.argmin()]; L = L.min()                                          # the real loss of the best
        if L > cur - 1e-6:
            fails += 1; beta, cur = fit(S, beta)
            if fails > 2: break
            continue
        c = c.clone(); c[ka[m]] = ja[m]; c[kb[m]] = jb[m]; S = Fs @ W[c]; beta, cur = fit(S, beta); fails = 0
    return c, cur
t0 = time.time(); stop = t0 + secs * SHARE; n = 0
name = lambda l, c: f'{src}/{l:.5f}_{bytes(c.cpu().numpy().astype(np.uint8)).hex()[:10]}.npy'
def pool():                                                   # (loss, bytes), best first; at most 24, no near-copies
    out = []
    for f in glob.glob(f'{src}/*.npy'):
        try: c = torch.tensor(np.load(f).astype(np.int64)).cuda()
        except Exception: continue
        out.append((fit(Fs @ W[c])[1], c, f))
    out.sort(key=lambda r: r[0]); keep = []
    for l, c, f in out:
        if len(keep) < 24 and all((c != k).sum() > 4 for _, k, _ in keep): keep.append((l, c, f))
    return keep
P = pool()
while len(P) < 6 and time.time() < stop:
    e, l = descend(torch.randint(1, 256, (N,), device='cuda'), stop); np.save(name(l, e), e.cpu().numpy()); P = pool()
while time.time() < stop:
    if n % 12 == 0: P = pool()
    a = P[min(int(rng.exponential(4)), len(P) - 1)][1]; b = P[rng.integers(len(P))][1]
    if rng.random() < 0.15: b = torch.randint(1, 256, (N,), device='cuda'); mask = torch.rand(N, device='cuda') < 0.12
    else: mask = torch.rand(N, device='cuda') < rng.uniform(0.2, 0.6)
    e = torch.where(mask, b, a); shake = torch.rand(N, device='cuda') < 0.04; e = torch.where(shake, torch.randint(1, 256, (N,), device='cuda'), e)
    e, l = descend(e, stop); n += 1
    if len(P) < 24 or l < P[-1][0]: np.save(name(l, e), e.cpu().numpy())
P = pool(); l, c, _ = P[0]; print(f'{dst}: {n} children, pool of {len(P)}, best loss {l:.4f}, search {acc(Fs, ys, c):.2f}, held out MNIST {acc(F[50000:], y[50000:], c):.2f} pen {acc(R[50000:], y[50000:], c):.2f}', flush=True)
# polish: singles and pairs of nearly neutral changes, judged by right answers among the training images (loss breaks ties)
c = P[rng.integers(min(3, len(P)))][1].clone(); stop = t0 + secs; best = (0, c)
while time.time() < stop:
    S = Fs @ W[c]; now = (S.argmin(1) == ys).sum(); D = W[None] - W[c][:, None]
    K, V = torch.arange(N, device='cuda').repeat_interleave(256), torch.arange(256, device='cuda').repeat(N)
    r = torch.cat([((S[:, None] + Fs[:, K[s]][:, :, None] * D[K[s], V[s]][None]).argmin(2) == ys[:, None]).sum(0) for s in torch.arange(N * 256, device='cuda').split(256)])
    m = r.argmax()
    if now > best[0]: best = (now.item(), c.clone())
    if r[m] > now: c[K[m]] = V[m]; continue
    T = r.topk(600).indices; A = T[torch.randint(0, 600, (6000,), device='cuda')]; B = T[torch.randint(0, 600, (6000,), device='cuda')]; ok = K[A] != K[B]; A, B = A[ok], B[ok]
    q = torch.cat([((S[:, None] + Fs[:, K[A[s]]][:, :, None] * D[K[A[s]], V[A[s]]][None] + Fs[:, K[B[s]]][:, :, None] * D[K[B[s]], V[B[s]]][None]).argmin(2) == ys[:, None]).sum(0) for s in torch.arange(len(A), device='cuda').split(256)])
    m = q.argmax()
    if q[m] >= now: c[K[A[m]]] = V[A[m]]; c[K[B[m]]] = V[B[m]]
c = best[1]; np.save(dst, c.cpu().numpy()); print(f'{dst}: polished: search {acc(Fs, ys, c):.2f}, held out MNIST {acc(F[50000:], y[50000:], c):.2f} pen {acc(R[50000:], y[50000:], c):.2f}', flush=True)
