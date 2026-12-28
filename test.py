#!/usr/bin/env python3
"""Run every version, unmodified, over MNIST and count the right answers. Run build.sh first; MNIST is downloaded to data/ on the first run.

    python3 test.py                 # the 10,000 test images, all versions
    python3 test.py train exe 1k    # the 60,000 training images, only some versions: exe 1k linux html pl
    python3 test.py shift           # the test images moved by 3 pixels in four directions
    python3 test.py pen             # the test images redrawn as thin lines with the programs' own pen, closer to a drawing with the mouse
Needs x86-64 Linux, numpy, gcc -m32 (gcc-multilib), a CPU with BMI2; node for tiny.html, perl for tiny.pl.
"""
import concurrent.futures as cf, gzip, os, subprocess, sys, urllib.request
from pathlib import Path
import numpy as np
os.chdir(Path(__file__).resolve().parent)
URL = 'https://ossci-datasets.s3.amazonaws.com/mnist/'
def load(kind):
    out = []
    for name, skip in (('images-idx3', 16), ('labels-idx1', 8)):
        f = Path('data') / f'{kind}-{name}-ubyte.gz'
        if not f.exists():
            f.parent.mkdir(exist_ok=True); urllib.request.urlretrieve(URL + f.name, f)
        out.append(np.frombuffer(gzip.open(f).read(), np.uint8, offset=skip))
    return out[0].reshape(-1, 28, 28), out[1]
def pen(x):                                                   # the digits thinned to one-pixel lines (Zhang-Suen) and drawn again with the programs' own 2 x 2 pen
    def part(z):
        z = z > 127
        for k in list(range(2)) * 12:
            p = np.pad(z, ((0, 0), (1, 1), (1, 1))); n = [p[:, 0:-2, 1:-1], p[:, 0:-2, 2:], p[:, 1:-1, 2:], p[:, 2:, 2:], p[:, 2:, 1:-1], p[:, 2:, :-2], p[:, 1:-1, :-2], p[:, :-2, :-2]]
            B = sum(a.astype(np.uint8) for a in n); A = sum((~n[i] & n[(i + 1) % 8]).astype(np.uint8) for i in range(8))
            c = ~(n[0] & n[2] & n[4]) & ~(n[2] & n[4] & n[6]) if k == 0 else ~(n[0] & n[2] & n[6]) & ~(n[0] & n[4] & n[6])
            z = z & ~((B >= 2) & (B <= 6) & (A == 1) & c)
        return (z | np.roll(z, 1, 1) | np.roll(z, 1, 2) | np.roll(z, (1, 1), (1, 2))) * np.uint8(255)
    with cf.ThreadPoolExecutor(6) as p: return np.concatenate(list(p.map(part, np.array_split(x, len(x) // 1000))))
def windows(exe):                                             # the exe's bytes with stand-ins for the six Windows functions (harness.c)
    sym = {l.split()[2]: l.split()[0] for l in subprocess.run(['nm', f'out/{exe}.elf'], capture_output=True, text=True, check=True).stdout.splitlines() if len(l.split()) == 3}
    subprocess.run(['gcc', '-m32', '-w', '-O1', '-ffreestanding', '-fno-pic', '-no-pie', '-fno-stack-protector', '-mno-sse', '-nostdlib', f'-DEXE="out/{exe}"', f'-DIAT=0x{sym["iat"]}', f'-DSTART=0x{sym["start"]}',
                    '-Wl,--section-start=.image=0x401000,-Ttext=0x500000,-z,execstack,--build-id=none', '-o', f'out/harness-{exe}', 'harness.c'], check=True)
    return [f'out/harness-{exe}']
def linux():                                                  # the program itself, its system calls answered by harness-linux.c
    subprocess.run(['gcc', '-O1', '-o', 'out/harness-linux', 'harness-linux.c'], check=True); return ['out/harness-linux', 'out/tiny-linux']
NODE = '''{const s=require("fs").readFileSync("tiny.html","utf8").match(/<script>([^]*)<\\/script>/)[1],I=require("fs").readFileSync(0);
globalThis.c={getContext:_=>({clearRect(){}})};globalThis.o={};(0,eval)(s);let r="";
for(let k=0;k<I.length;k+=784){R();for(let v=0;v<28;v++)for(let u=0;u<28;u++)X[(v+3)*32+u+3]=I[k+v*28+u];r+=K()}process.stdout.write(r)}'''
PERL = '''open F,"tiny.pl";local$/;$s=<F>;$s=~s/while\\(1\\).*//s;$s=~s/system"[^"]*";|print"[^"]*";|`[^`]*`/0;/g;eval$s;die$@ if$@;binmode STDIN;
while(read(STDIN,$i,784)==784){c;@i=unpack"C*",$i;for$v(0..27){@X[($v+3)*32+3..($v+3)*32+30]=@i[$v*28..$v*28+27]}print K()}'''
RUN = {'exe': ('tiny.exe', lambda: windows('tiny.exe')), '1k': ('tiny1k.exe', lambda: windows('tiny1k.exe')), 'linux': ('tiny-linux', linux),
       'html': ('tiny.html', lambda: ['node', '-e', NODE]), 'pl': ('tiny.pl', lambda: ['perl', '-e', PERL])}
def answers(cmd, x, jobs=min(8, os.cpu_count())):
    step = -(-len(x) // (jobs * 4)); parts = range(0, len(x), step)
    with cf.ThreadPoolExecutor(jobs) as p:
        r = list(p.map(lambda i: subprocess.run(['nice', *cmd], input=x[i:i + step].tobytes(), capture_output=True), parts))
    a = ''.join(q.stdout.decode() for q in r)
    if len(a) != len(x): sys.exit(f'{cmd[0]}: {len(a)} answers for {len(x)} images: ' + r[0].stderr.decode()[:300])
    return np.array([int(k) for k in a])
if __name__ == '__main__':
    args = sys.argv[1:]; what = args.pop(0) if args and args[0] in ('test', 'train', 'shift', 'pen') else 'test'
    x, y = load('train' if what == 'train' else 't10k'); seen = {}
    if what == 'pen': x = pen(x)
    for v in args or RUN:
        name, prepare = RUN[v]; cmd = prepare()
        if what == 'shift': a = np.concatenate([answers(cmd, np.roll(x, s, (1, 2))) for s in ((3, 0), (-3, 0), (0, 3), (0, -3))]); t = np.tile(y, 4)
        else: a, t = answers(cmd, x), y
        seen[v] = a; n = int((a == t).sum()); same = f', same answers as tiny1k.exe: {int((a == seen["1k"]).sum())}' if v in ('linux', 'html', 'pl') and '1k' in seen else ''
        print(f'{what}: {name}: {n} of {len(t)} right ({n / len(t):.2%}){same}', flush=True)
