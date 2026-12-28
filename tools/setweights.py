#!/usr/bin/env python3
"""Put weight bytes (.npy from search/) into every program: 54 -> weights54.s (tiny.exe), 83 -> weights83.s (the others), tiny.html and tiny.pl.

    python3 tools/setweights.py weights.npy
"""
import base64, os, re, sys
from pathlib import Path
import numpy as np
os.chdir(Path(__file__).resolve().parent.parent)
w = bytes(np.load(sys.argv[1]).astype(np.uint8)); assert len(w) in (54, 83), len(w)
Path(f'weights{len(w)}.s').write_text('# ' + str(len(w)) + ' weight bytes found by search/, one per feature; each one makes the ten weights of the digits 0-9\n.macro weight_bytes\n'
    + ''.join('  .byte ' + ', '.join('0x%02X' % b for b in w[i:i + 18]) + '\n' for i in range(0, len(w), 18)) + '.endm\n')
if len(w) == 83:
    for f, a, new in (('tiny.html', r'atob\("[^"]*"\)', f'atob("{base64.b64encode(w).decode()}")'), ('tiny.pl', r'pack"H\*","[^"]*"', f'pack"H*","{w.hex()}"')):
        s = Path(f).read_text(); assert len(re.findall(a, s)) == 1; Path(f).write_text(re.sub(a, lambda _: new, s))
