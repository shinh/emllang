#!/usr/bin/env python3
lines=[]
def emit(a,b,c=''):
    i=len(lines); lines.append([a,b,c]); return i

ONE='ONE'; ZERO='ZERO'; NINF='NINF'; ACONST='ACONST'
LIDX='LIDX'; SINIT='SINIT'
N=81
D=[f'D{d}' for d in range(N)]
Q=[[f'Q{d}_{c}' for c in range(10)] for d in range(N)] # c=9 means exhausted
CLUE=[f'C{d}' for d in range(N)]  # numeric 0..9, loaded from ASCII input

def E(x,c='exp'): return emit(x,ONE,c)
def nlog(x,c='-log'): return emit(NINF,x,c)
def neg(x,c='neg'): return nlog(E(x,c+':exp'),c)
def logv(x,c='log'):
    t=nlog(x,c+':-log'); t=E(t,c+':inv'); return nlog(t,c)
def add_pos(x,y,c='add'):
    lx=logv(x,c+':logx'); ny=neg(y,c+':negy'); eny=E(ny,c+':exp(-y)')
    return emit(lx,eny,c)
def sub_pos(x,y,c='sub'):
    lx=logv(x,c+':logx'); ey=E(y,c+':expy'); return emit(lx,ey,c)
def copy_nonneg(y,c='copy'):
    ly=logv(y,c+':log'); return emit(ly,ONE,c)
def inc(x,c='inc'): return add_pos(x,ONE,c)

def mul_int(x,n,name='mul-int'):
    if n==0: return ZERO
    if n==1: return x
    powers=[x]; k=1
    while (k<<1) <= n:
        powers.append(add_pos(powers[-1],powers[-1],f'{name}:x{k<<1}')); k <<= 1
    r=None; bit=0; m=n
    while m:
        if m&1:
            p=powers[bit]; r=p if r is None else add_pos(r,p,f'{name}:acc{bit}')
        m >>= 1; bit += 1
    return r

# robust constants
_e=emit(ONE,ONE,'e')
em1=emit(ONE,_e,'e-1')
v2=emit(em1,ONE,'v2')
_A=emit(v2,ONE,'A=263.734...')
ee=emit(_e,ONE,'exp(e)')
_zero=emit(ONE,ee,'0')
pinf=emit(ONE,_zero,'+inf')
_ninf=emit(ONE,pinf,'-inf')
expA=emit(_A,ONE,'exp(A)')
negA=emit(_ninf,expA,'-A sentinel')
one=emit(ONE,negA,'constant 1'); lines[one][0]=one
ZERO=_zero; NINF=_ninf; ACONST=_A; ONE=one

CONST={0:ZERO,1:ONE}
def make_const(n):
    if n in CONST: return CONST[n]
    a=n//2; b=n-a
    ca=make_const(a); cb=make_const(b)
    CONST[n]=add_pos(ca,cb,f'const {n}')
    return CONST[n]
for n in [2,9,10,48,82,254,292,300,500]: make_const(n)

def div_pos(x,y,c='div'):
    lx=logv(x,c+':lx'); ly=logv(y,c+':ly'); d=sub_pos(lx,ly,c+':difflog'); return E(d,c)
HALF=div_pos(ONE,make_const(2),'half')
C300_5=add_pos(make_const(300),HALF,'300.5')
C500_5=add_pos(make_const(500),HALF,'500.5')

# exact 0/1 boolean gadgets
def and2(a,b,name='and'):
    f=nlog(a,name+':faila'); h=emit(f,b,name+':h'); g=nlog(h,name+':gate'); return E(g,name+':bit')
def not_bit(b,name='not'):
    eb=E(b,name+':exp'); return emit(ZERO,eb,name)
def or2(a,b,name='or'):
    na=not_bit(a,name+':na'); nb=not_bit(b,name+':nb'); return not_bit(and2(na,nb,name+':andnot'),name+':out')
def or_bits(bs,name='or'):
    if not bs: return ZERO
    if len(bs)==1: return bs[0]
    # compact OR = NOT(AND(NOT bits)); accumulate AND in 0/+inf state for large banks
    if len(bs) < 4:
        r=bs[0]
        for i,b in enumerate(bs[1:],1): r=or2(r,b,f'{name}:{i}')
        return r
    ns=[not_bit(b,f'{name}:not{i}') for i,b in enumerate(bs)]
    st=ZERO
    for i,b in enumerate(ns):
        t=emit(st,b,f'{name}:acc{i}a'); st=emit(t,ee,f'{name}:acc{i}b')
    est=E(st,name+':expstate'); nst=nlog(est,name+':negstate'); abit=E(nst,name+':andbit')
    return not_bit(abit,name+':out')

# robust equality
eq_exp_ee=E(ee,'eq:exp(exp(e))')
eq_v0=emit(make_const(2),eq_exp_ee,'eq:v0')
_eq_logx={}; _eq_expc={}
def eq(x,cval,name='eq'):
    if x not in _eq_logx: _eq_logx[x]=logv(x,f'eq log {x}')
    lx=_eq_logx[x]
    if isinstance(cval,int):
        if cval not in _eq_expc: _eq_expc[cval]=E(make_const(cval),f'eq exp const {cval}')
        ec=_eq_expc[cval]
    else: ec=E(cval,name+':expc')
    d=emit(lx,ec,name+':d')
    ed=E(d,name+':ed'); nd=nlog(ed,name+':-d'); end=E(nd,name+':e-d')
    eend=E(end,name+':exp(e-d)'); nend=nlog(eend,name+':-e-d'); bend=E(nend,name+':exp(-e-d)')
    h=emit(d,bend,name+':h'); v=emit(h,eq_exp_ee,name+':v'); w=E(v,name+':w'); qw=E(w,name+':expw')
    g=emit(eq_v0,qw,name+':gate'); return E(g,name+':bit')

# conditional-write b: true -> positive BTRUE, false -> finite <-256 (no write)
Kcond=add_pos(ACONST,ee,'Kcond')
EXP_KCOND=E(Kcond,'exp Kcond')
def condb(bit,name='condb'):
    h1=E(bit,name+':e1'); h2=E(h1,name+':e2'); return emit(h2,EXP_KCOND,name)
BTRUE=condb(ONE,'BTRUE'); LBT=logv(BTRUE,'log BTRUE')
def cond_assign_row(desired,bit,name='cond-assign'):
    b=condb(bit,name+':b'); yp=add_pos(desired,LBT,name+':y+logB'); a=logv(yp,name+':a'); return emit(a,b,name)

# ---- Runtime puzzle loader: 81 ASCII digits ('0'..'9'), with optional newlines. ----
# LIDX counts digits, not input bytes. LF/CR are ignored, so both a single 81-digit
# line and a conventional 9-lines-of-9-digits board are accepted.
doneload=eq(LIDX,82,'loader done')
loadstep=not_bit(doneload,'loader active')
notloadstep=doneload
nlog_notload=nlog(notloadstep,'-log(not load)')
portmag=add_pos(ACONST,nlog_notload,'input port magnitude')
portb=neg(portmag,'input port')               # -inf while loading, -A afterward
srcraw=emit(ZERO,portb,'getc puzzle char: 1-log(c)')
logc=sub_pos(ONE,srcraw,'recover log(c)')
srcchar=E(logc,'puzzle char code')

# Ignore Unix LF and the CR of CRLF.  Before subtracting ASCII '0', map those
# byte values to 48 so all arithmetic stays in the non-negative numeric domain.
islf=eq(srcchar,10,'input is LF')
iscr=eq(srcchar,13,'input is CR')
isnewline=or2(islf,iscr,'input is newline')
notnewline=not_bit(isnewline,'input is digit')
loaddigit=and2(loadstep,notnewline,'loader digit active')
lfbias=mul_int(islf,38,'LF -> ASCII zero bias')
crbias=mul_int(iscr,35,'CR -> ASCII zero bias')
srcsafe=add_pos(add_pos(srcchar,lfbias,'newline-safe char LF'),crbias,'newline-safe char CR')
digit=sub_pos(srcsafe,make_const(48),'ASCII digit 0..9')

lidxeq=[]
for d in range(N): lidxeq.append(eq(LIDX,d+1,f'load index {d+1}'))
loadactive=[and2(loaddigit,lidxeq[d],f'load cell {d}') for d in range(N)]

# Clue comparisons. During loading these may see not-yet-loaded cells; search is disabled.
ceq=[]
for d in range(N):
    ceq.append([eq(CLUE[d],v,f'clue {d} == {v}') for v in range(10)])
blank=[ceq[d][0] for d in range(N)]
isclue=[not_bit(blank[d],f'cell {d} fixed clue') for d in range(N)]

# SINIT stays 1 throughout loading and for the first post-load round.  Search starts next round.
sready=not_bit(SINIT,'solver ready')
sinit_old=not_bit(sready,'solver init snapshot')
active=[and2(sready,D[d],f'active d{d}') for d in range(N)]

def peers_before(d):
    r,c=divmod(d,9); out=[]
    for i in range(d):
        ri,ci=divmod(i,9)
        if ri==r or ci==c or (ri//3==r//3 and ci//3==c//3): out.append(i)
    return out

# Sudoku conflict circuit.
conf=[]
for d in range(N):
    per=[]; prev=peers_before(d)
    for c in range(9):
        attacked=or_bits([Q[i][c] for i in prev],f'bad d{d} c{c}')
        per.append(and2(Q[d][c],attacked,f'conf d{d} c{c}'))
    conf.append(or_bits(per,f'conflict d{d}'))

ex=[]; conflict_evt=[]; valid_evt=[]
for d in range(N):
    exd=and2(active[d],Q[d][9],f'exhaust d{d}'); ex.append(exd)
    notex=not_bit(Q[d][9],f'notex d{d}')
    cf=and2(and2(active[d],notex,f'active-cand d{d}'),conf[d],f'conf evt d{d}'); conflict_evt.append(cf)
    nconf=not_bit(conf[d],f'nconf d{d}')
    vv=and2(and2(active[d],notex,f'active-validcand d{d}'),nconf,f'valid evt d{d}'); valid_evt.append(vv)
solution=valid_evt[N-1]

shift=[]
for d in range(N):
    terms=[conflict_evt[d]]
    if d==N-1: terms.append(solution)
    if d<N-1: terms.append(ex[d+1])
    shift.append(or_bits(terms,f'shift d{d}'))

dnew=[]
for d in range(N):
    terms=[conflict_evt[d]]
    if d==N-1: terms.append(solution)
    if d>0: terms.append(valid_evt[d-1])
    if d<N-1: terms.append(ex[d+1])
    dnew.append(or_bits(terms,f'Dnew d{d}'))

# Runtime clue-dependent initial candidate one-hot.
qinit=[[ZERO]*10 for _ in range(N)]
for d in range(N):
    qinit[d][0]=or2(ceq[d][0],ceq[d][1],f'init cand1 cell{d}')  # blank or fixed 1
    for c in range(1,9): qinit[d][c]=ceq[d][c+1]
    qinit[d][9]=ZERO

# Candidate next bits: fixed clues have one candidate then exhausted; blanks enumerate 1..9.
qnew=[[None]*10 for _ in range(N)]
for d in range(N):
    reset=ex[d]; moving=or2(reset,shift[d],f'moving d{d}'); hold=not_bit(moving,f'hold d{d}')
    shift_blank=and2(shift[d],blank[d],f'shift blank d{d}')
    shift_clue=and2(shift[d],isclue[d],f'shift clue d{d}')
    for c in range(10):
        terms=[and2(hold,Q[d][c],f'qhold {d},{c}'), and2(reset,qinit[d][c],f'qreset {d},{c}')]
        if 0 < c < 10: terms.append(and2(shift_blank,Q[d][c-1],f'qshift blank {d},{c}'))
        if c==9: terms.append(shift_clue)
        qnew[d][c]=or_bits(terms,f'Qnew {d},{c}')

# Decode candidate to numeric digit 1..9 for ASCII output.
digit_values=[]
for d in range(N):
    terms=[]
    for c in range(9):
        t=Q[d][c]
        for k in range(c): t=add_pos(t,Q[d][c],f'digitmul d{d} c{c} k{k}')
        terms.append(t)
    v=terms[0]
    for c,t in enumerate(terms[1:],1): v=add_pos(v,t,f'digitsum d{d} c{c}')
    digit_values.append(v)

# Solution-gated ASCII output.  False b is below -256; true b truncates to byte '1'..'9'.
outdelta=mul_int(solution,292,'output gate delta')
outden=sub_pos(C500_5,outdelta,'output denominator')  # 500.5 false, 208.5 true
nldelta=mul_int(solution,254,'newline gate delta')
nlden=sub_pos(C500_5,nldelta,'newline denominator')   # 500.5 false, 246.5 true
for d in range(N):
    b=sub_pos(digit_values[d],outden,f'output digit {d}')
    emit(ONE,b,f'putc digit {d}')
    if d%9==8:
        nb=sub_pos(ZERO,nlden,f'newline {d//9}')
        emit(ONE,nb,f'putc newline {d//9}')

# NaN iff solution, then halt after output rows.
sel=condb(solution,'halt selector'); ov=E(sel,'overflow iff solution'); nanflag=emit(ov,ov,'NaN iff solution')
emit(nanflag,nanflag,'halt')

# State rows, deliberately late so all combinational logic sees previous-round state.
state_map={}
# Loaded clue cells: exactly one conditional write each.
for d in range(N): state_map[CLUE[d]]=cond_assign_row(digit,loadactive[d],f'state clue {d}')
# LIDX increments while loading, then holds 82.
lidxnext=add_pos(LIDX,loaddigit,'next loader index')
state_map[LIDX]=copy_nonneg(lidxnext,'state loader index')
# Keep solver in init mode until a complete clue vector has been visible for a full round.
state_map[SINIT]=copy_nonneg(not_bit(doneload,'next solver init'),'state solver init')

# D/Q are continuously initialized while SINIT=1, then switch to normal search updates.
def mux_sinit(normal,initbit,name):
    a=and2(sready,normal,name+':normal'); b=and2(sinit_old,initbit,name+':init'); return or2(a,b,name+':mux')
for d in range(N):
    initbit=ONE if d==0 else ZERO
    state_map[D[d]]=copy_nonneg(mux_sinit(dnew[d],initbit,f'init D{d}'),f'state D{d}')
for d in range(N):
    for c in range(10):
        state_map[Q[d][c]]=copy_nonneg(mux_sinit(qnew[d][c],qinit[d][c],f'init Q{d}_{c}'),f'state Q{d}_{c}')

# Patch symbolic state references.
for row in lines:
    for j in (0,1):
        x=row[j]
        if isinstance(x,str):
            if x in state_map: row[j]=state_map[x]
            elif x=='ONE': row[j]=ONE
            elif x=='ZERO': row[j]=ZERO
            elif x=='NINF': row[j]=NINF
            elif x=='ACONST': row[j]=ACONST
            else: raise RuntimeError(f'unpatched symbol {x}')

print('# Runtime-input Sudoku solver. stdin: exactly 81 ASCII digits, 0 = blank.')
for a,b,c in lines: print(f'{a} {b}' + (f' # {c}' if c else ''))
