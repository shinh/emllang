#!/usr/bin/env python3
# Generate a straight-line emllang program computing pi with 9 iterations
# of Gauss-Legendre.  The runtime numerical backend must provide enough
# precision; emllang_mp.rb defaults to 3000 decimal digits.

lines = []
ONE = object()
NINF = object()
ZERO = object()
C = object()
C2 = object()
CHALF = object()
HALF = object()


def emit(a, b, comment=''):
    i = len(lines)
    lines.append([a, b, comment])
    return i


def E(x, comment='exp'):
    return emit(x, ONE, comment)


def ln(x, comment='ln'):
    t0 = emit(ONE, x, comment + ':1')
    t1 = emit(t0, ONE, comment + ':2')
    return emit(ONE, t1, comment)


def neg(x, comment='neg'):
    ex = E(x, comment + ':exp')
    return emit(NINF, ex, comment)


def sub_pos(a, b, comment='sub'):
    # a >= 0. b may have either sign.  Result may have either sign.
    la = ln(a, comment + ':ln_a')
    eb = E(b, comment + ':exp_b')
    return emit(la, eb, comment)


def add_pos(a, b, comment='add'):
    # a >= 0. b may have either sign, and a+b must be positive for callers
    # that later take logs.  a+b = eml(ln(a), exp(-b)).
    la = ln(a, comment + ':ln_a')
    nb = neg(b, comment + ':neg_b')
    enb = E(nb, comment + ':exp_neg_b')
    return emit(la, enb, comment)


def signed_add(x, y, comment='sadd'):
    # C=4096 is larger than the magnitude of every negative logarithm in
    # the 9-iteration computation at 1000-digit accuracy.
    u = add_pos(C, x, comment + ':C+x')
    v = add_pos(C, y, comment + ':C+y')
    s = add_pos(u, v, comment + ':sum_shifted')
    return sub_pos(s, C2, comment)


def mul_pos(a, b, comment='mul'):
    # a,b >= 0.  Zero is supported through ln(0)=-inf.
    la = ln(a, comment + ':ln_a')
    lb = ln(b, comment + ':ln_b')
    ls = signed_add(la, lb, comment + ':add_logs')
    return E(ls, comment)


def inv_pos(a, comment='inv'):
    la = ln(a, comment + ':ln')
    nla = neg(la, comment + ':neg_ln')
    return E(nla, comment)


def div_pos(a, b, comment='div'):
    ib = inv_pos(b, comment + ':inv_b')
    return mul_pos(a, ib, comment)


def half_signed(x, comment='half_signed'):
    # (C+x)/2 - C/2, avoiding log of a negative x.
    u = add_pos(C, x, comment + ':shift')
    h = mul_pos(u, HALF, comment + ':half_shifted')
    return sub_pos(h, CHALF, comment)


def sqrt_pos(a, comment='sqrt'):
    la = ln(a, comment + ':ln')
    h = half_signed(la, comment + ':half_ln')
    return E(h, comment)


# Bootstrap extended-real constants using only initial literal 1.
# ONE is patched to the final halt cell, whose initial value is 1 until
# the program reaches it.
e = emit(ONE, ONE, 'e')
ee = emit(e, ONE, 'exp(e)')
zero = emit(ONE, ee, 'zero = ln(1)')
pinf = emit(ONE, zero, '+inf')
ninf = emit(ONE, pinf, '-inf')
nan = emit(pinf, pinf, 'nan = inf-inf')

# Positive integers 2,4,...,8192 using the positive-add gadget.
vals = {1: ONE}
v = ONE
for k in range(1, 14):
    v = add_pos(v, v, f'const {1<<k}')
    vals[1 << k] = v

two = vals[2]
four = vals[4]
c_half = vals[2048]
c = vals[4096]
c2 = vals[8192]
half = inv_pos(two, '1/2')
quarter = inv_pos(four, '1/4')

# Patch symbolic arithmetic constants now that they exist.
# (Actual patching is done at the end.)

# Gauss-Legendre initial state.
a = ONE
sqrt2 = sqrt_pos(two, 'sqrt2')
b = inv_pos(sqrt2, 'b0=1/sqrt2')
t = quarter
p = ONE

for it in range(9):
    s = add_pos(a, b, f'i{it}:a+b')
    an = mul_pos(s, HALF, f'i{it}:a_next')
    ab = mul_pos(a, b, f'i{it}:a*b')
    bn = sqrt_pos(ab, f'i{it}:b_next')
    d = sub_pos(a, an, f'i{it}:d=a-a_next')
    d2 = mul_pos(d, d, f'i{it}:d^2')
    pd2 = mul_pos(p, d2, f'i{it}:p*d^2')
    tn = sub_pos(t, pd2, f'i{it}:t_next')
    pn = add_pos(p, p, f'i{it}:p_next')
    a, b, t, p = an, bn, tn, pn

s = add_pos(a, b, 'final:a+b')
s2 = mul_pos(s, s, 'final:(a+b)^2')
fourt = mul_pos(four, t, 'final:4t')
pi = div_pos(s2, fourt, 'pi')

emit(nan, pi, 'output pi as arbitrary-precision decimal')
halt = emit(nan, nan, 'halt')

# Resolve symbols.
repl = {
    ONE: halt,
    NINF: ninf,
    ZERO: zero,
    C: c,
    C2: c2,
    CHALF: c_half,
    HALF: half,
}
for row in lines:
    for j in (0, 1):
        if row[j] in repl:
            row[j] = repl[row[j]]

for a0, b0, cmt in lines:
    print(f'{a0} {b0}' + (f' # {cmt}' if cmt else ''))
