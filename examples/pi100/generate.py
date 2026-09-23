#!/usr/bin/env python3
import argparse, math
ap=argparse.ArgumentParser(); ap.add_argument('--digits',type=int,default=100); args=ap.parse_args()
ND=args.digits
if ND != 100: raise SystemExit('currently validated for --digits 100')
L=10*ND//3+1
lines=[]
def emit(a,b,c=''):
    i=len(lines); lines.append([a,b,c]); return i
ONE='ONE'; INIT='INIT'
S=[f'S{i}' for i in range(1,L+1)]  # stores A_i + 1
P1='P1'; N1='N1'; R1='R1'          # pred+1, nines+1, round+1

def E(x,c='exp'): return emit(x,ONE,c)
# bootstrap
e=emit(ONE,ONE,'e'); em1=emit(ONE,e,'e-1'); v2=emit(em1,ONE,'v2'); BIG=emit(v2,ONE,'A')
ee=emit(e,ONE,'exp(e)'); ZERO=emit(ONE,ee,'0'); PINF=emit(ONE,ZERO,'+inf'); NINF=emit(ONE,PINF,'-inf')
expBIG=emit(BIG,ONE,'exp(A)'); negBIG=emit(NINF,expBIG,'-A sentinel'); one=emit(ONE,negBIG,'one'); lines[one][0]=one; ONE=one

def nlog(x,c='-log'): return emit(NINF,x,c)
def logv(x,c='log'):
    t=nlog(x,c+':nl'); t=E(t,c+':inv'); return nlog(t,c)
def neg(x,c='neg'): return nlog(E(x,c+':exp'),c)
def add_pos(x,y,c='add'):
    # x>=0. y may be signed, but |positive y| must be below underflow trouble (~745).
    lx=logv(x,c+':lx'); ny=neg(y,c+':ny'); eny=E(ny,c+':eny'); return emit(lx,eny,c)
def sub_pos(x,y,c='sub'):
    # x>=0, 0<=y<~709.
    lx=logv(x,c+':lx'); ey=E(y,c+':ey'); return emit(lx,ey,c)
def copy_nonneg(x,c='copy'):
    lx=logv(x,c+':log'); return emit(lx,ONE,c)

def NOT(a,c='not'):
    ea=E(a,c+':e'); return emit(ZERO,ea,c)
def AND(a,b,c='and'):
    f=nlog(a,c+':fa'); h=emit(f,b,c+':h'); g=nlog(h,c+':g'); return E(g,c)
def OR(a,b,c='or'):
    return NOT(AND(NOT(a,c+':na'),NOT(b,c+':nb'),c+':nn'),c+':out')

def bits_eq(a,n,c='eq'):
    terms=[]
    for i,x in enumerate(a): terms.append(x if ((n>>i)&1) else NOT(x,f'{c}:{i}:not'))
    if not terms:return ONE
    r=terms[0]
    for i,x in enumerate(terms[1:],1):r=AND(r,x,f'{c}:a{i}')
    return r

CONST={0:ZERO,1:ONE}
def make_const(n):
    if n in CONST:return CONST[n]
    # Ensure second addend stays <= 512, avoiding exp(-y) underflow.
    if n>600:
        a=n-512; b=512
    else:
        a=n//2; b=n-a
    CONST[n]=add_pos(make_const(a),make_const(b),f'const{n}')
    return CONST[n]

# cached logs for fast multiplication/division by integer constants >1
LOG={}; LOGLOG={}
def prep_int(n):
    if n<=1:return
    if n not in LOG:
        cn=make_const(n); LOG[n]=logv(cn,f'log const {n}'); LOGLOG[n]=logv(LOG[n],f'loglog const {n}')
def mul_int(x,n,c='mul'):
    if n==0:return ZERO
    if n==1:return x
    prep_int(n)
    # log(nx)=log n + log x = log n - log(1/x)
    invx=E(nlog(x,c+':-logx'),c+':invx')
    s=emit(LOGLOG[n],invx,c+':logprod')
    return E(s,c)
def div_int(x,n,c='div'):
    if n==1:return x
    prep_int(n)
    # t=log n-log x, then exp(-t)=x/n
    t=emit(LOGLOG[n],x,c+':logn-logx')
    return E(neg(t,c+':neg'),c)

TWO=make_const(2); SIXTEEN=make_const(16); THIRTYTWO=make_const(32); C100=make_const(100); C600=make_const(600)
ONE16=div_int(ONE,16,'1/16'); ONE32=div_int(ONE,32,'1/32')
# midpoint after three exponentials between +/- 1/32. This turns the tiny quotient-comparison gap into >1.
zneg=neg(ONE32,'-1/32')
for j in range(3): zneg=E(zneg,f'cmp zneg e{j}')
zpos=ONE32
for j in range(3): zpos=E(zpos,f'cmp zpos e{j}')
mid_sum=add_pos(zneg,zpos,'cmp midpoint sum'); CMPMID=div_int(mid_sum,2,'cmp midpoint')

# exact 0/1 discriminator. Input d is guaranteed either <= about -1 or >= about +1.
def sign_wide(d,c='sign'):
    z=d
    for j in range(4): z=E(z,f'{c}:tower{j}')
    lz=logv(z,c+':logtower')
    m=sub_pos(lz,C100,c+':minus100')  # false -> very negative; true -> +inf
    t=E(m,c+':tiny-or-inf'); t=E(t,c+':one-or-inf')
    inv=E(nlog(t,c+':nlog'),c+':inv') # false -> 1 exactly, true -> 0
    return NOT(inv,c+':bit')

# Compare cur >= threshold where both are on a /16 lattice, and threshold is halfway
# between two adjacent lattice values. nearest cases differ by +/-1/32.
def ge_scaled16(cur, threshold_half, c='ge16'):
    d=sub_pos(cur,threshold_half,c+':d')
    z=d
    for j in range(3): z=E(z,f'{c}:magnify{j}')
    dd=sub_pos(z,CMPMID,c+':center')
    return sign_wide(dd,c+':sign')

# Robust integer comparison for approximate integers: compare x >= n via threshold n-1/2.
HALF=div_int(ONE,2,'1/2')
_GEITH={}
def ge_integer(x,n,c='gei'):
    if n:
        if n not in _GEITH: _GEITH[n]=sub_pos(make_const(n),HALF,f'ge threshold {n}-1/2')
        th=_GEITH[n]
    else: th=ZERO
    d=sub_pos(x,th,c+':d')
    # +/- 1/2 already has a wide enough gap after five exps.
    z=d
    for j in range(5): z=E(z,f'{c}:tower{j}')
    lz=logv(z,c+':logtower')
    m=sub_pos(lz,C600,c+':minus600')
    t=E(m,c+':tiny-or-inf'); t=E(t,c+':one-or-inf')
    inv=E(nlog(t,c+':nlog'),c+':inv')
    return NOT(inv,c+':bit')
def eq_integer(x,n,c='eqi'):
    return AND(ge_integer(x,n,c+':ge'),NOT(ge_integer(x,n+1,c+':ge1'),c+':notnext'),c+':and')

# Multiply exact bit by positive constant value. Most constants are >=1; a handful
# of tiny /16 terms use a shifted log path.
def gate_const(bit,val,val_ge_1,c='gatec'):
    lv=logv(val,c+':logv')
    lb=logv(bit,c+':logb')
    if val_ge_1:
        s=add_pos(lv,lb,c+':sumlog')
        return E(s,c+':out')
    # All such constants here are >=3/16, so +2 makes log(val)+2 positive.
    L=add_pos(TWO,lv,c+':shiftlog')
    s=add_pos(L,lb,c+':sumlogshift')
    y=E(s,c+':scaled') # val*e^2 or 0
    # divide by e^2: log(e^2)=2, loglog(e^2)=log 2
    t=emit(LOG[2],y,c+':2-logy') # exp(log2)=2
    return E(neg(t,c+':negdiv'),c+':out')

# Reconstruct nonnegative integer from exact little-endian bits, using Horner.
def bits_to_num(bits,c='b2n'):
    v=bits[-1]
    for i,b in list(enumerate(bits[:-1]))[::-1]:
        v=add_pos(v,v,f'{c}:{i}:dbl')
        v=add_pos(v,b,f'{c}:{i}:add')
    return v

# Effective A+1 state. Physical state is 1; first round needs 3 (A=2).
twoinit=mul_int(INIT,2,'2*INIT')
SIX16=div_int(make_const(6),16,'global 6/16')
Seff=[add_pos(S[i],twoinit,f'init S{i+1}') for i in range(L)]

# Decimal spigot, right to left. qbits are exact binary bits of carry.
qbits=[ZERO]*5
Snew=[None]*L
for idx in range(L-1,-1,-1):
    i=idx+1; d=(10 if i==1 else 2*i-1)
    # x = 10*(S-1)+q*i. Work with cur = 1 + x/16.
    qnum=bits_to_num(qbits,f'i{i}:qnum')
    tenS=mul_int(Seff[idx],10,f'i{i}:10S')
    tenS16=div_int(tenS,16,f'i{i}:10S/16')
    if i==1:
        qi16=div_int(qnum,16,f'i{i}:q/16')
    else:
        qi=mul_int(qnum,i,f'i{i}:qi')
        qi16=div_int(qi,16,f'i{i}:qi/16')
    cur=add_pos(tenS16,qi16,f'i{i}:sumscaled')
    # subtract 10/16 because S=A+1, then add 1 bias => +6/16 net.
    cur=add_pos(cur,SIX16,f'i{i}:cur=1+x/16')

    d16=div_int(make_const(d),16,f'i{i}:d/16')
    newq=[]
    for w in (16,8,4,2,1):
        term=mul_int(d16,w,f'i{i}:term{w}') if w>1 else d16
        # threshold = 1 + term - 1/32
        th=add_pos(ONE,term,f'i{i}:th{w}:plus1')
        th=sub_pos(th,ONE32,f'i{i}:th{w}:halfstep')
        bit=ge_scaled16(cur,th,f'i{i}:qbit{w}')
        newq.append((w,bit))
        gated=gate_const(bit,term,(w*d)>=16,f'i{i}:take{w}')
        cur=sub_pos(cur,gated,f'i{i}:remain{w}')
    # little endian q bits
    qmap={w:b for w,b in newq}
    qbits=[qmap[1],qmap[2],qmap[4],qmap[8],qmap[16]]

    # cur = 1 + remainder/16. Convert to r+16, then greedily quantize to exact bits.
    rp16=mul_int(cur,16,f'i{i}:r+16')
    width=max(1,(d-1).bit_length())
    rbits=[ZERO]*width
    work=rp16
    for b in range(width-1,-1,-1):
        w=1<<b
        bit=ge_integer(work,16+w,f'i{i}:rbit{b}')
        rbits[b]=bit
        gated=mul_int(bit,w,f'i{i}:rsub{b}') if w>1 else bit
        work=sub_pos(work,gated,f'i{i}:rremain{b}')
    rnum=bits_to_num(rbits,f'i{i}:rnum')
    Snew[idx]=add_pos(ONE,rnum,f'i{i}:Snew')

# qdigit is final carry from i=1
qd=bits_to_num(qbits,'qdigit')
q9=bits_eq(qbits,9,'q9'); q10=bits_eq(qbits,10,'q10'); ordinary=NOT(OR(q9,q10,'q9or10'),'ordinary')
after_first=ge_integer(R1,2,'after first')
main_ord=AND(ordinary,after_first,'main ordinary'); main_carry=AND(q10,after_first,'main carry')
final=eq_integer(R1,100,'final R1=100'); point=eq_integer(R1,2,'point R1=2')

# predigit+1 state update
qd1=add_pos(qd,ONE,'qd+1')
def gate_var(bit,x,c='gatevar'):
    # x>=1
    lx=logv(x,c+':logx'); lb=logv(bit,c+':logb'); s=add_pos(lx,lb,c+':sum'); return E(s,c+':out')
p_keep=gate_var(q9,P1,'P keep'); p_carry=q10; p_ord=gate_var(ordinary,qd1,'P ordinary')
pnew=add_pos(p_keep,p_carry,'P sum1'); pnew=add_pos(pnew,p_ord,'P sum2')
n_keep=gate_var(q9,N1,'N keep'); nnew=add_pos(ONE,n_keep,'Nnew')
rnew=add_pos(R1,ONE,'Rnew')

# byte output helpers
NEG1=neg(ONE,'byte -1'); BYTE_EPS=E(NEG1,'byte eps')
BYTE_BASE=add_pos(make_const(300),BYTE_EPS,'byte base')
DIGIT_C0=add_pos(make_const(208),e,'digit C0')
DIGIT_C=add_pos(DIGIT_C0,HALF,'digit C+half')
def out_char(enable,code,c):
    # false -> <-256 no-op, true -> desired negative byte.
    delta=44+code
    t=mul_int(enable,delta,c+':delta') if delta>1 else enable
    mag=sub_pos(BYTE_BASE,t,c+':mag'); b=neg(mag,c+':b'); emit(ONE,b,c+':putc')

def out_digit_value(enable,val,c):
    H=E(nlog(enable,c+':nlog-enable'),c+':H') # enable1=>1, 0=>+inf
    Cminus=sub_pos(DIGIT_C,val,c+':C-val')
    expcv=E(Cminus,c+':exp')
    b=emit(H,expcv,c+':b'); emit(ONE,b,c+':putc')

pred= sub_pos(P1,ONE,'pred=P1-1')
out_digit_value(main_ord,pred,'out pred')
out_digit_value(main_carry,P1,'out carry pred+1')
for k in range(1,ND+1):
    has=ge_integer(N1,k+1,f'nines>={k}')
    out_char(AND(main_ord,has,f'buf9en{k}'),ord('9'),f'buf9#{k}')
    out_char(AND(main_carry,has,f'buf0en{k}'),ord('0'),f'buf0#{k}')
out_char(point,ord('.'),'point')
out_digit_value(final,qd,'final digit')
out_char(final,10,'newline')

# late state writes
state={}
for i in range(L): state[S[i]]=copy_nonneg(Snew[i],f'state S{i+1}')
state[P1]=copy_nonneg(pnew,'state P1'); state[N1]=copy_nonneg(nnew,'state N1'); state[R1]=copy_nonneg(rnew,'state R1')
state[INIT]=copy_nonneg(ZERO,'state INIT=0')
# halt iff final
K=add_pos(BIG,ee,'Khalt'); expK=E(K,'expKhalt'); h1=E(final,'halt:e1'); h2=E(h1,'halt:e2'); sel=emit(h2,expK,'halt:sel'); ov=E(sel,'halt:ov'); nan=emit(ov,ov,'halt:nan'); emit(nan,nan,'halt')

for row in lines:
    for j in (0,1):
        x=row[j]
        if isinstance(x,str):
            if x in state: row[j]=state[x]
            elif x=='ONE': row[j]=ONE
            else: raise RuntimeError('unpatched '+x)
for a,b,c in lines: print(f'{a} {b}'+(f' # {c}' if c else ''))
