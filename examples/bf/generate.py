#!/usr/bin/env python3
import argparse

ap=argparse.ArgumentParser()
ap.add_argument('--prog-size', type=int, default=32)
ap.add_argument('--tape-size', type=int, default=8)
args=ap.parse_args()
P=args.prog_size; T=args.tape_size

lines=[]

def emit(a,b,c=''):
    i=len(lines); lines.append([a,b,c]); return i

ONE='ONE'; ZERO='ZERO'; NINF='NINF'; A='A'
INIT='INIT'; LOAD='LOAD'; LIDX='LIDX'; PC='PC'; MODE='MODE'; DEPTH='DEPTH'; PTR='PTR'
LP=[f'LP{j}' for j in range(P)]
CODEB=[[f'CODEB{k}_{j}' for j in range(P)] for k in range(3)]
TAPE=[f'TAPE{k}' for k in range(T)]

def E(x,c='exp'): return emit(x,ONE,c)
def nlog(x,c='-log'): return emit(NINF,x,c)
def neg(x,c='neg'):
    ex=E(x,c+':exp')
    return nlog(ex,c)
def logv(x,c='log'):
    a=nlog(x,c+':-log')
    b=E(a,c+':inv')
    return nlog(b,c)
def sub_pos(x,y,c='sub'):
    # x - y, x must be >=0; y arbitrary finite/inf
    lx=logv(x,c+':logx')
    ey=E(y,c+':expy')
    return emit(lx,ey,c)
def add_pos(x,y,c='add'):
    # x+y, x >= 0, y arbitrary
    lx=logv(x,c+':logx')
    ny=neg(y,c+':negy')
    eny=E(ny,c+':exp(-y)')
    return emit(lx,eny,c)
def inc(x,c='inc'):
    ex=E(x,c+':ex')
    nx=nlog(ex,c+':-x')
    enx=E(nx,c+':e-x')
    return emit(ZERO,enx,c)
def copy_nonneg(y,c='copy'):
    # eml(log(y),1)=y, including y=0 under this interpreter's IEEE semantics.
    ly=logv(y,c+':log')
    return emit(ly,ONE,c)

def sum_bits(bs,c='sum'):
    s=ONE
    for q,b in enumerate(bs): s=add_pos(s,b,f'{c}:add{q}')
    return sub_pos(s,ONE,c)

def double_nonneg(x,c='double'):
    s=inc(x,c+':x+1')
    s=add_pos(s,x,c+':1+2x')
    return sub_pos(s,ONE,c)

def scale_pow2(x,n,c='scale'):
    assert n and (n&(n-1))==0
    y=x
    k=1
    while k<n:
        y=double_nonneg(y,f'{c}x{k*2}')
        k*=2
    return y

# bootstrap compatible with user's real interpreter
_e=emit(ONE,ONE,'e')
em1=emit(ONE,_e,'e-1')
v2=emit(em1,ONE,'v2=exp(e-1)')
_A=emit(v2,ONE,'A=263.734...')
ee=emit(_e,ONE,'exp(e)=15.154...')
_zero=emit(ONE,ee,'0')
pinf=emit(ONE,_zero,'+inf')
_ninf=emit(ONE,pinf,'-inf')
expA=emit(_A,ONE,'exp(A)')
negA=emit(_ninf,expA,'-A sentinel')
one=emit(ONE,negA,'constant 1 (no-op)'); lines[one][0]=one

# Integer constants.  Small PC/load indices are built by successor; sparse
# large constants are synthesized by a balanced addition DAG instead of paying
# four EMLs for every integer up to 257.
CONST={1:one,0:_zero}
for n in range(2,P+2):
    CONST[n]=inc(CONST[n-1],f'const {n}')

def make_const(n):
    if n in CONST: return CONST[n]
    a=n//2; b=n-a
    ca=make_const(a); cb=make_const(b)
    CONST[n]=add_pos(ca,cb,f'const {n}')
    return CONST[n]

for n in [ord(c)+1 for c in ['+','-','>','<','.', '[',']','\n']] + [257]:
    make_const(n)
# Bias the output denominator slightly above 257 so Ruby Float#to_i
# truncation is stable even if synthesized 257 rounded down by ~1 ulp.
_neg20=neg(CONST[20],'output epsilon -20')
_out_eps=E(_neg20,'output epsilon exp(-20)')
OUT257=add_pos(CONST[257],_out_eps,'output 257+eps')

# Equality gadget, algebraically the same robust construction as the original,
# but with common subexpressions and EML identities exposed directly.
eq_exp_ee=E(ee,'eq:exp(exp(e))')
eq_v0=emit(CONST[2],eq_exp_ee,'eq:v0=exp(2)-exp(e)')
_eq_logx={}
_eq_expc={}

def eq(x,cval,name='eq'):
    # d = x-c. Cache log(x), which is especially valuable for CODE[j],
    # compared against all opcode constants every round.
    key=('x',x)
    if key not in _eq_logx:
        _eq_logx[key]=logv(x,f'eq shared log {x}')
    lx=_eq_logx[key]
    if isinstance(cval,int):
        if cval not in _eq_expc:
            _eq_expc[cval]=E(CONST[cval],f'eq shared exp const {cval}')
        ec=_eq_expc[cval]
    else:
        ec=E(cval,name+':expc')
    d=emit(lx,ec,name+':d')                 # x-c
    ed=E(d,name+':ed')                      # e^d
    nd=nlog(ed,name+':-d')                  # -d, reusing e^d
    end=E(nd,name+':e-d')                   # e^-d
    eend=E(end,name+':exp(e-d)')
    nend=nlog(eend,name+':-e-d')            # -e^-d
    bend=E(nend,name+':exp(-e-d)')
    h=emit(d,bend,name+':h')                 # e^d + e^-d
    v=emit(h,eq_exp_ee,name+':v')            # exp(h)-exp(e)
    w=E(v,name+':w')
    qw=E(w,name+':exp(w)')
    g=emit(eq_v0,qw,name+':gate')            # w0-w: 0 or <= about -800
    bit=E(g,name+':bit')                     # 1 or exact-underflow 0
    return g,bit

def and2(a,b,name='and2'):
    # Inputs are exact 0/1 bits returned by eq().
    f=nlog(a,name+':faila')
    h=emit(f,b,name+':h')
    g=nlog(h,name+':gate')
    return E(g,name+':bit')

def and_bits(bs,name='and'):
    assert bs
    r=bs[0]
    for i,b in enumerate(bs[1:],1):
        r=and2(r,b,f'{name}:{i}')
    return r,r

def not_bit(b,name='not'):
    eb=E(b,name+':exp')
    return emit(ZERO,eb,name)

def or_bits(bs,name='or'):
    assert bs
    if len(bs)==1: return bs[0]
    if len(bs) < 4:
        ns=[not_bit(b,f'{name}:not{i}') for i,b in enumerate(bs)]
        r=ns[0]
        for i,b in enumerate(ns[1:],1): r=and2(r,b,f'{name}:and{i}')
        return not_bit(r,name+':out')
    # OR = NOT(AND(NOT b_i)).  For the large mutually-exclusive selector
    # banks, accumulate AND in the state 0=true, +inf=false with two EMLs
    # per input instead of a 4-EML pairwise boolean AND.
    ns=[not_bit(b,f'{name}:not{i}') for i,b in enumerate(bs)]
    st=ZERO
    for i,b in enumerate(ns):
        t=emit(st,b,f'{name}:acc{i}a')
        st=emit(t,ee,f'{name}:acc{i}b')
    est=E(st,name+':expstate')
    nst=nlog(est,name+':negstate')
    abit=E(nst,name+':andbit')
    return not_bit(abit,name+':out')

# conditional-write b: true -> huge positive BTRUE, false -> -A-ish (<-256 finite)
Kcond=add_pos(_A,ee,'Kcond=A+exp(e)')
EXP_KCOND=E(Kcond,'exp Kcond')
def condb(bit,name='condb'):
    h1=E(bit,name+':e1')
    h2=E(h1,name+':e2')
    # exp(h2)-Kcond, directly as eml(h2, exp(Kcond)).
    return emit(h2,EXP_KCOND,name)
BTRUE=condb(ONE,'BTRUE')
LBT=logv(BTRUE,'log BTRUE')

def cond_assign_row(desired,bit,name='cond-assign'):
    b=condb(bit,name+':b')
    yp=add_pos(desired,LBT,name+':y+logB')
    a=logv(yp,name+':a')
    return emit(a,b,name)

# ---- source loader from character stdin --------------------------------
# One bootstrap round initializes a one-hot loader pointer without consuming
# input.  Thereafter LP shifts right once per input byte.  Numeric LIDX is
# kept only as the final source-length marker for halt; the P equality tests
# formerly used to select the load slot disappear.
ready=not_bit(INIT,'loader ready')
loadstep=and2(LOAD,ready,'effective load')
notloadstep=not_bit(loadstep,'not effective load')
nlog_notloadstep=nlog(notloadstep,'-log(1-loadstep)')
portmag=add_pos(_A,nlog_notloadstep,'port magnitude')
portb=neg(portmag,'source input port') # -inf while actually loading, -A otherwise
srcraw=emit(ZERO,portb,'getc while loading: 1-log(c)')
logc=sub_pos(ONE,srcraw,'recover log(c)')
srcchar=E(logc,'source char c')
srcval=inc(srcchar,'source char +1')
_,nlbit=eq(srcval,ord('\n')+1,'newline?')
notnl=not_bit(nlbit,'not newline')
_,saw_nl=and_bits([loadstep,nlbit],'saw newline')
not_saw_nl=not_bit(saw_nl,'not saw newline')
_,newload=and_bits([LOAD,not_saw_nl],'new LOAD')
notload=not_bit(LOAD,'not load')
runbit=and2(notload,ready,'run bit')

loadactive=[]
for j in range(P):
    loadactive.append(and2(loadstep,LP[j],f'load active {j}'))

# 0 = NOP/unknown/newline, 1..7 = + - > < . [ ]
opcode={'+':1,'-':2,'>':3,'<':4,'.':5,'[':6,']':7}
srcop={}
for op,code in opcode.items():
    _,srcop[op]=eq(srcval,ord(op)+1,f'source is {repr(op)}')

# Because exactly one srcop can be true, these are the three opcode bits.
def or_subset(xs,name):
    return or_bits(xs,name) if len(xs)>1 else xs[0]
srcbits=[]
for k in range(3):
    xs=[srcop[op] for op,code in opcode.items() if code & (1<<k)]
    srcbits.append(or_subset(xs,f'source opcode bit{k}'))

# ROM representation is inverted to exploit the VM's initial value 1:
# stored 1 => logical bit 1, stored 2 => logical bit 0.  Thus a 1-bit needs
# no write at load time; only zero bits are conditionally changed to 2.
# For a true gate condb() gives the fixed positive BTRUE.  Precompute the
# first operand that makes eml(a,BTRUE)=2.
_set2sum=add_pos(CONST[2],LBT,'set2: 2+logBTRUE')
SET2A=logv(_set2sum,'set2 a')
def cond_set2_row(bit,name='set2'):
    b=condb(bit,name+':gate')
    return emit(SET2A,b,name)

# ---- execution decode ---------------------------------------------------
pceq=[]
for j in range(P):
    _,b=eq(PC,j+1,f'pc == {j+1}')
    pceq.append(b)

# Recover each logical ROM bit (2-stored is 0/1), select the bit at PC with
# the one-hot pceq vector, then decode the 3-bit current opcode globally.
LOG2=logv(CONST[2],'log2')
def bit_from_stored(s,name):
    es=E(s,name+':expstored')
    return emit(LOG2,es,name+':2-stored')

curbits=[]
for k in range(3):
    terms=[]
    for j in range(P):
        lb=bit_from_stored(CODEB[k][j],f'code bit{k} slot{j}')
        terms.append(and2(pceq[j],lb,f'select bit{k} slot{j}'))
    curbits.append(or_bits(terms,f'current opcode bit{k}'))

b0,b1,b2=curbits
nb0=not_bit(b0,'not opcode b0')
nb1=not_bit(b1,'not opcode b1')
nb2=not_bit(b2,'not opcode b2')

def dec3(x0,x1,x2,name):
    return and_bits([x0,x1,x2],name)[1]

# Decode 1..7.  runbit/mode gating is done below as before.
opbits={}
opbits['+']=dec3(b0,nb1,nb2,'opcode +')
opbits['-']=dec3(nb0,b1,nb2,'opcode -')
opbits['>']=dec3(b0,b1,nb2,'opcode >')
opbits['<']=dec3(nb0,nb1,b2,'opcode <')
opbits['.']=dec3(b0,nb1,b2,'opcode .')
opbits['[']=dec3(nb0,b1,b2,'opcode [')
opbits[']']=dec3(b0,b1,b2,'opcode ]')

# mode bits: 1 normal,2 fwd scan,3 back scan
_,mN=eq(MODE,1,'mode normal')
_,mF=eq(MODE,2,'mode fwd')
_,mB=eq(MODE,3,'mode back')
_,rN=and_bits([runbit,mN],'run normal')
_,rF=and_bits([runbit,mF],'run fwd')
_,rB=and_bits([runbit,mB],'run back')

# pointer selection + current-cell zero
ptreq=[]; zeropairs=[]
for k in range(T):
    _,pb=eq(PTR,k+1,f'ptr == {k+1}')
    ptreq.append(pb)
    _,zb=eq(TAPE[k],1,f'tape{k} zero') # tape stores byte+1
    _,pair=and_bits([pb,zb],f'current zero @{k}')
    zeropairs.append(pair)
cellzero=or_bits(zeropairs,'current cell zero')
cellnonzero=not_bit(cellzero,'current cell nonzero')

# normal actions
_,PLUS=and_bits([rN,opbits['+']],'PLUS')
_,MINUS=and_bits([rN,opbits['-']],'MINUS')
_,RIGHT=and_bits([rN,opbits['>']],'RIGHT')
_,LEFT=and_bits([rN,opbits['<']],'LEFT')
_,DOT=and_bits([rN,opbits['.']],'DOT')
_,startF=and_bits([rN,opbits['['],cellzero],'start forward scan')
_,startB=and_bits([rN,opbits[']'],cellnonzero],'start backward scan')
_,depth1=eq(DEPTH,1,'depth == 1')
_,endF=and_bits([rF,opbits[']'],depth1],'end forward scan')
_,endB=and_bits([rB,opbits['['],depth1],'end backward scan')
_,fL=and_bits([rF,opbits['[']],'fwd saw [')
_,fR=and_bits([rF,opbits[']']],'fwd saw ]')
_,bR=and_bits([rB,opbits[']']],'back saw ]')
_,bL=and_bits([rB,opbits['[']],'back saw [')

# dot output: one potential writer per tape cell
for k in range(T):
    _,active=and_bits([DOT,ptreq[k]],f'dot ptr {k}')
    inactive=not_bit(active,f'not dot ptr {k}')
    penalty=scale_pow2(inactive,256,f'output penalty {k}')
    den=add_pos(OUT257,penalty,f'output den {k}')
    bout=sub_pos(TAPE[k],den,f'output b {k}') # active: byte+1 -257 = byte-256
    emit(ONE,bout,f'putc tape{k} if active')

# halt when PC reaches the source-newline slot.  LIDX is incremented once
# on the newline-loading round, so newline slot iff PC+1 == final LIDX.
pcnext=inc(PC,'PC+1 for end test')
_,atend=eq(pcnext,LIDX,'end-of-BF-source')
_,haltbit=and_bits([runbit,atend],'halt active')
nh=not_bit(haltbit,'not halt')
hinf=nlog(nh,'halt inf')
hy=E(hinf,'halt y')
hval=sub_pos(hy,hy,'halt NaN')
emit(hval,hval,'HALT')

# ---- next-state arithmetic, all based on old state ----------------------
# LOAD/newload was computed at the input port; LIDX advances only on real
# input rounds (the bootstrap initialization round consumes no character).
newlidx=add_pos(LIDX,loadstep,'new loader index')

# One-hot loader pointer.  LP0 is 1 only on the bootstrap round; thereafter
# each real input round moves the token one slot to the right.
# For j>0 retain the AND gate (0=true / -inf=false) and let the actual
# LP state row be its final exp().  This avoids materializing a bit and then
# copying it through four more EMLs.
newlp_gate=[None]*P
for j in range(1,P):
    f=nlog(loadstep,f'new LP{j}:fail load')
    h=emit(f,LP[j-1],f'new LP{j}:h')
    newlp_gate[j]=nlog(h,f'new LP{j}:gate')

# PC delta = rN+rF-rB +2*endB -2*startB
fw=or_bits([rN,rF],'pc forward modes')
pc1=add_pos(PC,fw,'pc + fwd')
pc2=sub_pos(pc1,rB,'pc - back')
twoEndB=double_nonneg(endB,'2 endB')
pc3=add_pos(pc2,twoEndB,'pc +2endB')
twoStartB=double_nonneg(startB,'2 startB')
newpc=sub_pos(pc3,twoStartB,'new PC')

# MODE delta +startF +2startB -endF -2endB
m1=add_pos(MODE,startF,'mode +startF')
twoStartB2=double_nonneg(startB,'mode 2startB')
m2=add_pos(m1,twoStartB2,'mode +2startB')
m3=sub_pos(m2,endF,'mode -endF')
twoEndB2=double_nonneg(endB,'mode 2endB')
newmode=sub_pos(m3,twoEndB2,'new MODE')

# DEPTH delta in scan modes; correction keeps depth=1 on scan completion
d1=add_pos(DEPTH,fL,'depth + fL')
d2=sub_pos(d1,fR,'depth - fR')
d3=add_pos(d2,endF,'depth reset f')
d4=add_pos(d3,bR,'depth + bR')
d5=sub_pos(d4,bL,'depth - bL')
newdepth=add_pos(d5,endB,'new DEPTH')

# PTR
ptr1=add_pos(PTR,RIGHT,'ptr + right')
newptr=sub_pos(ptr1,LEFT,'new PTR')

# tape candidates (+/- only; no wrapping, assumes no underflow)
newtape=[]
for k in range(T):
    _,pa=and_bits([PLUS,ptreq[k]],f'plus tape{k}')
    _,ma=and_bits([MINUS,ptreq[k]],f'minus tape{k}')
    t1=add_pos(TAPE[k],pa,f'tape{k}+plus')
    t2=sub_pos(t1,ma,f'tape{k}-minus')
    newtape.append(t2)

# ---- state rows ----------------------------------------------------------
# 3-bit opcode ROM.  Initial 1 means logical one.  For each zero bit of
# the source opcode, write 2 exactly once when that slot is loaded.
codeb_idx=[[None]*P for _ in range(3)]
for k in range(3):
    ns=not_bit(srcbits[k],f'not source bit{k}')
    for j in range(P):
        trig=and2(loadactive[j],ns,f'load zero bit{k} slot{j}')
        codeb_idx[k][j]=cond_set2_row(trig,f'CODEB{k}_{j} load0')

# LP0 must see the old INIT value, so update it before the INIT state row.
lp_idx=[None]*P
lp_idx[0]=copy_nonneg(INIT,'LP0 state')
for j in range(1,P):
    lp_idx[j]=E(newlp_gate[j],f'LP{j} state')
init_idx=emit(ONE,ee,'INIT state = 0')
load_idx=copy_nonneg(newload,'LOAD state')
lidx_idx=copy_nonneg(newlidx,'LIDX state')
pc_idx=copy_nonneg(newpc,'PC state')
mode_idx=copy_nonneg(newmode,'MODE state')
depth_idx=copy_nonneg(newdepth,'DEPTH state')
ptr_idx=copy_nonneg(newptr,'PTR state')
tape_idx=[]
for k in range(T): tape_idx.append(copy_nonneg(newtape[k],f'TAPE{k} state'))

# symbol patching
sym={ONE:one,ZERO:_zero,NINF:_ninf,A:_A,INIT:init_idx,LOAD:load_idx,LIDX:lidx_idx,PC:pc_idx,MODE:mode_idx,DEPTH:depth_idx,PTR:ptr_idx}
for j,name in enumerate(LP): sym[name]=lp_idx[j]
for k in range(3):
    for j,symname in enumerate(CODEB[k]): sym[symname]=codeb_idx[k][j]
for k,s in enumerate(TAPE): sym[s]=tape_idx[k]
for row in lines:
    for z in (0,1):
        if isinstance(row[z],str): row[z]=sym[row[z]]

for a,b,c in lines:
    print(f'{a} {b}' + (f' # {c}' if c else ''))
