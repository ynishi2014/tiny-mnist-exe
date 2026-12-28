"""How good are sets of weight bytes on the training images held out from the search, as they are and drawn with the pen?   python3 search/weigh.py a.npy ..."""
import sys, torch, numpy as np
from features import table
d = torch.load('out/features.pt'); W = table().float(); W[0] = 0
for f in sys.argv[1:]:
    c = np.load(f).astype(int); r = [((d[k][s, :len(c)] @ W[c]).argmin(1) == d['y'][s]).float().mean().item() * 100 for k in 'FP' for s in (slice(0, 50000), slice(50000, None))]
    print(f'{f}: {len(c)} bytes: MNIST %.2f, held out %.2f | pen %.2f, held out %.2f' % tuple(r))
