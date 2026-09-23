#!/usr/bin/env python3
import sys, os
import mpmath as mp

prec = int(os.getenv('EML_PREC', '3000'))
out_digits = int(os.getenv('EML_OUT_DIGITS', '1000'))
mp.mp.dps = prec

prog=[]
with open(sys.argv[1]) as f:
    for line in f:
        line=line.split('#',1)[0].strip()
        if not line: continue
        toks=line.split()
        if len(toks)!=2: raise RuntimeError('Invalid number of inputs')
        prog.append(tuple(map(int,toks)))

mem=[mp.mpf(1) for _ in prog]
NINF=mp.ninf
ZERO=mp.mpf(0)

def isnan(x): return mp.isnan(x)
def isfinite(x): return mp.isfinite(x)
def blog(x):
    if x == 0: return mp.ninf
    return mp.log(x)

def fmt(x,n):
    # n digits after decimal, rounded by mp.nstr via fixed formatting
    return f'{float(x):.{n}f}' if n <= 15 else mp.nstr(x, n+2, strip_zeros=False, min_fixed=-10**9, max_fixed=10**9)

ip=0
while True:
    ai,bi=prog[ip]
    a,b=mem[ai],mem[bi]
    if isnan(a):
        if isnan(b): break
        # pi is in [1,10), so n+1 significant digits = n after decimal.
        s=mp.nstr(b, out_digits+1, strip_zeros=False, min_fixed=-1000000, max_fixed=1000000)
        sys.stdout.write(s+'\n')
        ip=(ip+1)%len(prog); continue
    if isnan(b):
        line=sys.stdin.readline()
        b=mp.mpf(line.strip()) if line else ZERO
    if b < 0:
        if not isfinite(b):
            c=sys.stdin.buffer.read(1)
            b=mp.mpf(c[0] if c else 0)
        elif b >= -256:
            sys.stdout.buffer.write(bytes([int(b)%256])); sys.stdout.buffer.flush()
    if b >= 0:
        mem[ip]=mp.exp(a)-blog(b)
    ip=(ip+1)%len(prog)
