#!/usr/bin/env python3
import argparse
from fractions import Fraction

ap=argparse.ArgumentParser(description='Generate a state-machine Mandelbrot renderer for real emllang')
ap.add_argument('--width', type=int, default=48)
ap.add_argument('--height', type=int, default=24)
ap.add_argument('--iters', type=int, default=3)
ap.add_argument('--shift', type=int, default=12, help='positive offset used to encode signed z/c components')
args=ap.parse_args()
W,H,N=args.width,args.height,args.iters
if W < 2 or H < 2: raise SystemExit('width/height must be >=2')
if N < 1: raise SystemExit('iters must be >=1')
if N > 3:
    raise SystemExit('current real-number backend safely supports at most 3 iterations on ordinary Mandelbrot viewports; zoom in or extend the generator before using >3')
MVAL=args.shift

lines=[]
def emit(a,b,c=''):
    i=len(lines); lines.append([a,b,c]); return i
ONE='ONE'; ZERO='ZERO'; NINF='NINF'; X='X'; Y='Y'; INIT='INIT'
def E(x,c='exp'): return emit(x,ONE,c)
def nlog(x,c='-log'): return emit(NINF,x,c)
def neg(x,c='neg'):
    return nlog(E(x,c+':exp'),c)
def logv(x,c='log'):
    t=nlog(x,c+':-log'); t=E(t,c+':inv'); return nlog(t,c)
def add_pos(x,y,c='add'):
    # x >= 0, y >= 0 in this generator.
    lx=logv(x,c+':logx'); ny=neg(y,c+':negy'); eny=E(ny,c+':exp(-y)')
    return emit(lx,eny,c)
def sub_pos(x,y,c='sub'):
    # x >= 0, y >= 0; result may be signed, but callers keep ordinary data positive.
    lx=logv(x,c+':logx'); ey=E(y,c+':expy'); return emit(lx,ey,c)
def inc(x,c='inc'):
    ex=E(x,c+':ex'); nx=nlog(ex,c+':-x'); enx=E(nx,c+':e-x'); return emit(ZERO,enx,c)
def copy_nonneg(y,c='copy'):
    ly=logv(y,c+':log'); return emit(ly,ONE,c)

# robust constants / control values
_e=emit(ONE,ONE,'e')
em1=emit(ONE,_e,'e-1')
v2=emit(em1,ONE,'v2')
_A=emit(v2,ONE,'A=263...')
ee=emit(_e,ONE,'exp(e)')
_zero=emit(ONE,ee,'0')
pinf=emit(ONE,_zero,'+inf')
_ninf=emit(ONE,pinf,'-inf')
expA=emit(_A,ONE,'exp(A)')
negA=emit(_ninf,expA,'no-op sentinel')
one=emit(ONE,negA,'constant 1'); lines[one][0]=one
ONE=one; ZERO=_zero; NINF=_ninf

CONST={0:ZERO,1:ONE}
def make_const(n):
    if n < 0: raise ValueError(n)
    if n in CONST: return CONST[n]
    # balanced DAG rather than successor chain
    a=n//2; b=n-a
    ca=make_const(a); cb=make_const(b)
    CONST[n]=add_pos(ca,cb,f'const {n}')
    return CONST[n]

def mul_int(x,n,name='mul-int'):
    if n==0: return ZERO
    if n==1: return x
    # binary doubling/addition, x nonnegative.
    powers=[x]
    k=1
    while (k<<1) <= n:
        powers.append(add_pos(powers[-1],powers[-1],f'{name}:x{k<<1}'))
        k <<= 1
    r=None
    bit=0
    m=n
    while m:
        if m & 1:
            p=powers[bit]
            r=p if r is None else add_pos(r,p,f'{name}:acc{bit}')
        m >>= 1; bit += 1
    return r

def div_pos(x,y,c='div'):
    # x>0,y>0 in uses below.
    lx=logv(x,c+':lx'); ly=logv(y,c+':ly'); d=sub_pos(lx,ly,c+':difflog'); return E(d,c)

def frac_const(q,name='frac'):
    q=Fraction(q)
    if q < 0: raise ValueError(q)
    whole=q.numerator//q.denominator
    rem=q.numerator%q.denominator
    if rem==0: return make_const(whole)
    f=div_pos(make_const(rem),make_const(q.denominator),name+':fraction')
    return f if whole==0 else add_pos(make_const(whole),f,name)

def mul_pos(x,y,c='mul'):
    # x,y strictly positive for all uses in orbit formulas (shift encoding).
    lx=logv(x,c+':lx'); ly=logv(y,c+':ly'); s=add_pos(lx,ly,c+':sumlog'); return E(s,c)

# exact-0/1 boolean gadgets and robust equality

def and2(a,b,name='and'):
    f=nlog(a,name+':faila'); h=emit(f,b,name+':h'); g=nlog(h,name+':gate'); return E(g,name+':bit')
def not_bit(b,name='not'):
    eb=E(b,name+':exp'); return emit(ZERO,eb,name)

eq_exp_ee=E(ee,'eq:exp(exp(e))')
C2=make_const(2)
eq_v0=emit(C2,eq_exp_ee,'eq:v0')
_eq_logx={}; _eq_expc={}
def eq(x,cval,name='eq'):
    if x not in _eq_logx: _eq_logx[x]=logv(x,f'eq log {x}')
    lx=_eq_logx[x]
    if isinstance(cval,int):
        if cval not in _eq_expc: _eq_expc[cval]=E(make_const(cval),f'eq exp {cval}')
        ec=_eq_expc[cval]
    else: ec=E(cval,name+':expc')
    d=emit(lx,ec,name+':d')
    ed=E(d,name+':ed'); nd=nlog(ed,name+':-d'); end=E(nd,name+':e-d')
    eend=E(end,name+':exp(e-d)'); nend=nlog(eend,name+':-e-d'); bend=E(nend,name+':exp(-e-d)')
    h=emit(d,bend,name+':h'); v=emit(h,eq_exp_ee,name+':v'); w=E(v,name+':w'); qw=E(w,name+':expw')
    g=emit(eq_v0,qw,name+':gate'); return E(g,name+':bit')

# One-shot runtime float input. emllang's float-input path can only preserve
# nonnegative values, so the viewport is supplied in the same shifted coordinate
# system used internally: sx = x + M, sy = y + M.  One value per line:
#   sxmin, sxmax, symin, symax
# For the ordinary [-2,1] x [-1,1] view with M=12, input 10,13,11,13.
#
# input_b is NaN on the first VM round and -300 afterwards.  Thus each read
# instruction consumes one float exactly once, then becomes a no-write state cell.
not_init=not_bit(INIT,'not INIT')
gate_inf=nlog(not_init,'INIT -> +inf')      # INIT=1 -> +inf, INIT=0 -> 0
c301g=add_pos(make_const(301),gate_inf,'301 + INITinf')
expc301g=E(c301g,'exp(301 + INITinf)')
input_b=emit(gate_inf,expc301g,'NaN first round, -300 later')

def read_positive_float(name):
    raw=emit(ZERO,input_b,f'read {name}: 1-log(x)')
    lx=sub_pos(ONE,raw,f'recover log({name})')
    return E(lx,f'recover {name}')

sxmin=read_positive_float('sxmin')
sxmax=read_positive_float('sxmax')
symin=read_positive_float('symin')
symax=read_positive_float('symax')

# 1-based raster counters. Initial VM memory is 1, so no bootstrap is needed.
row_end=eq(X,W,'x == width')
last_row=eq(Y,H,'y == height')
done=and2(row_end,last_row,'last pixel')

# Coordinates in shifted space. Use X/Y directly so no division-by-zero path exists.
# sx = sxmin + (sxmax-sxmin)*(X-1)/(W-1)
#    = (sxmin-stepx) + stepx*X.
spanx=sub_pos(sxmax,sxmin,'runtime span x')
spany=sub_pos(symax,symin,'runtime span y')
coord_scale=16
stepx=div_pos(mul_int(spanx,coord_scale,'scaled runtime span x'),make_const((W-1)*coord_scale),'runtime step x')
stepy=div_pos(mul_int(spany,coord_scale,'scaled runtime span y'),make_const((H-1)*coord_scale),'runtime step y')
base_x=sub_pos(sxmin,stepx,'runtime base x')
base_y=sub_pos(symin,stepy,'runtime base y')
cxterm=mul_pos(X,stepx,'cx step*X')
cyterm=mul_pos(Y,stepy,'cy step*Y')
cxshift=add_pos(base_x,cxterm,'cx shifted')
cyshift=add_pos(base_y,cyterm,'cy shifted')

# Unroll only iterations, not pixels. Every VM round renders one pixel.
M=make_const(MVAL); TWO_M=make_const(2*MVAL); TWO_M2=make_const(2*MVAL*MVAL)
u=M; v=M
for k in range(N):
    u2=mul_pos(u,u,f'iter{k}:u2'); v2=mul_pos(v,v,f'iter{k}:v2')
    tv=mul_pos(TWO_M,v,f'iter{k}:2Mv'); tu=mul_pos(TWO_M,u,f'iter{k}:2Mu')
    posu=add_pos(u2,tv,f'iter{k}:posu1'); posu=add_pos(posu,cxshift,f'iter{k}:posu2')
    negu=add_pos(v2,tu,f'iter{k}:negu')
    un=sub_pos(posu,negu,f'iter{k}:u')

    uv=mul_pos(u,v,f'iter{k}:uv'); twouv=add_pos(uv,uv,f'iter{k}:2uv')
    posv=add_pos(twouv,TWO_M2,f'iter{k}:posv1'); posv=add_pos(posv,cyshift,f'iter{k}:posv2')
    negv=add_pos(tu,tv,f'iter{k}:negv')
    vn=sub_pos(posv,negv,f'iter{k}:v')
    u,v=un,vn

# Smooth printable mapping based on final |z|^2.  Compute the two
# squares separately as (u-M)^2 and (v-M)^2.  This matters for emllang:
# combining -2M(u+v) first can exceed exp()'s binary64 range even when each
# individual subtraction is perfectly representable.
u2=mul_pos(u,u,'d2:u2'); v2=mul_pos(v,v,'d2:v2')
tu=mul_pos(TWO_M,u,'d2:2Mu'); tv=mul_pos(TWO_M,v,'d2:2Mv')
up=add_pos(u2,mul_pos(M,M,'d2:M2u'),'d2:u2+M2')
vp=add_pos(v2,mul_pos(M,M,'d2:M2v'),'d2:v2+M2')
du2=sub_pos(up,tu,'d2:(u-M)^2')
dv2=sub_pos(vp,tv,'d2:(v-M)^2')
d2=add_pos(du2,dv2,'d2')
# Robust bounded shade.  The shifted-coordinate d2 formula can acquire tiny
# negative roundoff near the set boundary, so bias it well away from zero.
# shade = 93*129/(129+d2), roughly 93 at d2=0 and 47 at d2=125.
denom=add_pos(make_const(129),d2,'129+d2')
ratio=div_pos(make_const(129),denom,'129/(129+d2)')
shade=mul_pos(make_const(93),ratio,'shade')
# b=shade-223.5 -> Ruby putc maps this to printable ASCII 33..126.
outbase=frac_const(Fraction(447,2),'223.5')
bchar=sub_pos(shade,outbase,'pixel output byte')
emit(ONE,bchar,'putc pixel')

# Newline only at row end: active b=-246.5 (truncates to byte 10), otherwise < -256 => no-op.
half=frac_const(Fraction(1,2),'half')
not_row_end=not_bit(row_end,'not row end')
penalty=mul_int(not_row_end,256,'newline penalty')
newline_den=add_pos(make_const(247),penalty,'newline 247+penalty')
newline_b=sub_pos(half,newline_den,'conditional newline')
emit(ONE,newline_b,'putc newline iff row end')

# Halt after last pixel, after its char/newline have been emitted.
Kcond=add_pos(_A,ee,'Kcond'); EXP_KCOND=E(Kcond,'exp Kcond')
def condb(bit,name='condb'):
    h1=E(bit,name+':e1'); h2=E(h1,name+':e2'); return emit(h2,EXP_KCOND,name)
sel=condb(done,'halt selector'); ov=E(sel,'overflow iff done'); nanflag=emit(ov,ov,'NaN iff done')
emit(nanflag,nanflag,'halt')

# Next counters: X <- X+1-W*row_end, Y <- Y+row_end.
x1=inc(X,'X+1'); wre=mul_int(row_end,W,'W*row_end'); xnext=sub_pos(x1,wre,'next X')
ynext=add_pos(Y,row_end,'next Y')
xidx=copy_nonneg(xnext,'state X')
yidx=copy_nonneg(ynext,'state Y')
initidx=copy_nonneg(ZERO,'state INIT=0')
state_map={'X':xidx,'Y':yidx,'INIT':initidx,'ONE':ONE,'ZERO':ZERO,'NINF':NINF}

for row in lines:
    for j in (0,1):
        if isinstance(row[j],str):
            if row[j] not in state_map: raise RuntimeError(f'unpatched {row[j]}')
            row[j]=state_map[row[j]]

print(f'# Runtime-input Mandelbrot renderer: {W}x{H}, {N} iterations. stdin: sxmin, sxmax, symin, symax (one nonnegative float per line), where s = coordinate + {MVAL}.')
for a,b,c in lines:
    print(f'{a} {b}' + (f' # {c}' if c else ''))
