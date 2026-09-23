#!/usr/bin/env python3
lines=[]

def emit(a,b,c=''):
    i=len(lines); lines.append([a,b,c]); return i

ONE='ONE'; ZERO='ZERO'; NINF='NINF'; ACONST='ACONST'; INIT='INIT'; COUNT='COUNT'
N=81
D=[f'D{d}' for d in range(N)]
Q=[[f'Q{d}_{c}' for c in range(10)] for d in range(N)] # c=9 means exhausted
# Wikipedia-style puzzle, 0 = blank
PUZZLE='034608910602195348190342567859061423426803791713920856961537084287419605345286170'
assert len(PUZZLE)==81

def E(x,c='exp'): return emit(x,ONE,c)
def nlog(x,c='-log'): return emit(NINF,x,c)
def neg(x,c='neg'):
    return nlog(E(x,c+':exp'),c)
def logv(x,c='log'):
    t=nlog(x,c+':-log'); t=E(t,c+':inv'); return nlog(t,c)
def add_pos(x,y,c='add'):
    # x >= 0, y arbitrary
    lx=logv(x,c+':logx')
    ny=neg(y,c+':negy')
    eny=E(ny,c+':exp(-y)')
    return emit(lx,eny,c)
def sub_pos(x,y,c='sub'):
    # x >= 0
    lx=logv(x,c+':logx'); ey=E(y,c+':expy'); return emit(lx,ey,c)
def copy_nonneg(y,c='copy'):
    ly=logv(y,c+':log'); return emit(ly,ONE,c)
def inc(x,c='inc'): return add_pos(x,ONE,c)

# bootstrap: same robust constants as earlier programs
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

# patch names later
ZERO=_zero; NINF=_ninf; ACONST=_A; ONE=one

# Boolean gadgets on exact 0/1.
def and2(a,b,name='and'):
    # NOT a represented via -log(a): +inf if a=0, 0 if a=1.
    f=nlog(a,name+':faila')
    h=emit(f,b,name+':h')
    g=nlog(h,name+':gate')
    return E(g,name+':bit')
def not_bit(b,name='not'):
    eb=E(b,name+':exp')
    return emit(ZERO,eb,name)   # 1-b for b in {0,1}
def or2(a,b,name='or'):
    na=not_bit(a,name+':na'); nb=not_bit(b,name+':nb')
    return not_bit(and2(na,nb,name+':andnot'),name+':out')
def or_bits(bs,name='or'):
    if not bs: return ZERO
    r=bs[0]
    for i,b in enumerate(bs[1:],1): r=or2(r,b,f'{name}:{i}')
    return r

def mux_init(normal, initval, ready, name):
    # INIT is 1 only on bootstrap round; ready=NOT INIT.
    nr=and2(ready,normal,name+':normal')
    if initval:
        return or2(INIT,nr,name+':init1')
    return nr

# equality only needed for final count check. Robust gadget copied from BF generator.
CONST={0:ZERO,1:ONE}
def make_const(n):
    if n in CONST: return CONST[n]
    if n <= 9:
        # Build small constants by successor chain.
        k=max(k for k in CONST if k < n)
        while k<n:
            CONST[k+1]=inc(CONST[k],f'const {k+1}')
            k+=1
        return CONST[n]
    a=n//2; b=n-a
    ca=make_const(a); cb=make_const(b)
    CONST[n]=add_pos(ca,cb,f'const {n}')
    return CONST[n]

make_const(9); make_const(93)
eq_exp_ee=E(ee,'eq:exp(exp(e))')
eq_v0=emit(CONST[2],eq_exp_ee,'eq:v0')
_eq_logx={}; _eq_expc={}
def eq(x,cval,name='eq'):
    if x not in _eq_logx: _eq_logx[x]=logv(x,f'eq log {x}')
    lx=_eq_logx[x]
    if isinstance(cval,int):
        if cval not in _eq_expc: _eq_expc[cval]=E(CONST[cval],f'eq exp const {cval}')
        ec=_eq_expc[cval]
    else: ec=E(cval,name+':expc')
    d=emit(lx,ec,name+':d')
    ed=E(d,name+':ed'); nd=nlog(ed,name+':-d'); end=E(nd,name+':e-d')
    eend=E(end,name+':exp(e-d)'); nend=nlog(eend,name+':-e-d'); bend=E(nend,name+':exp(-e-d)')
    h=emit(d,bend,name+':h'); v=emit(h,eq_exp_ee,name+':v'); w=E(v,name+':w'); qw=E(w,name+':expw')
    g=emit(eq_v0,qw,name+':gate'); bit=E(g,name+':bit')
    return g,bit

# INIT starts as 1. Search activity is disabled on the bootstrap round.
ready=not_bit(INIT,'ready')
active=[and2(ready,D[d],f'active d{d}') for d in range(N)]

# Sudoku conflict circuit. Candidate c means digit c+1; c=9 means exhausted.
# A candidate is invalid if the same digit already occurs in an earlier cell in
# its row/column/3x3 box, or if it disagrees with a fixed clue.
def peers_before(d):
    r,c=divmod(d,9)
    out=[]
    for i in range(d):
        ri,ci=divmod(i,9)
        if ri==r or ci==c or (ri//3==r//3 and ci//3==c//3): out.append(i)
    return out

conf=[]
for d in range(N):
    per=[]
    clue=int(PUZZLE[d])
    prev=peers_before(d)
    for c in range(9):
        bad=[Q[i][c] for i in prev]
        attacked=or_bits(bad,f'bad d{d} c{c}')
        per.append(and2(Q[d][c],attacked,f'conf d{d} c{c}'))
    conf.append(or_bits(per,f'conflict d{d}'))

ex=[]; conflict_evt=[]; valid_evt=[]
for d in range(N):
    exd=and2(active[d],Q[d][9],f'exhaust d{d}')
    ex.append(exd)
    notex=not_bit(Q[d][9],f'notex d{d}')
    cf=and2(and2(active[d],notex,f'active-validcand d{d}'),conf[d],f'conf evt d{d}')
    conflict_evt.append(cf)
    nconf=not_bit(conf[d],f'nconf d{d}')
    vv=and2(and2(active[d],notex,f'active-validcand2 d{d}'),nconf,f'valid evt d{d}')
    valid_evt.append(vv)

solution=valid_evt[N-1]
done=ex[0]

# Candidate shift event: conflict, a solution at row 7, or child exhaustion.
shift=[]
for d in range(N):
    terms=[conflict_evt[d]]
    if d==N-1: terms.append(solution)
    if d<N-1: terms.append(ex[d+1])
    shift.append(or_bits(terms,f'shift d{d}'))

# Normal next depth bits.
dnew=[]
for d in range(N):
    terms=[conflict_evt[d]]
    if d==N-1: terms.append(solution)               # after solution remain at row 7
    if d>0: terms.append(valid_evt[d-1])          # descend from parent
    if d<N-1: terms.append(ex[d+1])                 # backtrack from child
    dnew.append(or_bits(terms,f'Dnew d{d}'))

# Candidate next bits. RESET on own exhaustion, SHIFT otherwise, else HOLD.
qnew=[[None]*10 for _ in range(N)]
for d in range(N):
    reset=ex[d]
    moving=or2(reset,shift[d],f'moving d{d}')
    hold=not_bit(moving,f'hold d{d}')
    clue=int(PUZZLE[d])
    for c in range(10):
        terms=[and2(hold,Q[d][c],f'qhold {d},{c}')]
        if clue:
            cc=clue-1
            if c==cc: terms.append(reset)
            if c==9: terms.append(and2(shift[d],Q[d][cc],f'qshift clue {d}'))
        else:
            if c==0: terms.append(reset)
            if c>0: terms.append(and2(shift[d],Q[d][c-1],f'qshift {d},{c}'))
        qnew[d][c]=or_bits(terms,f'Qnew {d},{c}')

# A solution event is enough: this program prints the first solution and halts.
trigger=solution

# Conditional selector used to synthesize NaN on the solution round.
Kcond=add_pos(ACONST,ee,'Kcond')
EXP_KCOND=E(Kcond,'exp Kcond')
def condb(bit,name='condb'):
    h1=E(bit,name+':e1'); h2=E(h1,name+':e2')
    return emit(h2,EXP_KCOND,name)
sel=condb(trigger,'final selector')
ov=E(sel,'overflow iff solution')
nanflag=emit(ov,ov,'NaN iff solution')

# Output gate: false -> -300 (no-op), true -> -(256-byte), which Ruby putc
# emits as the requested byte modulo 256. Build the two constants and select
# using a 0/1 bit with ordinary eml arithmetic.
# We use a generic mux via boolean-controlled NaN-like infinities indirectly:
# emit one output instruction per possible digit. A false gate gets -300;
# true gets the desired negative byte code.
CONSTNEG={}
def neg_const(n):
    # n positive, return -n
    if n not in CONSTNEG: CONSTNEG[n]=neg(make_const(n),f'neg const {n}')
    return CONSTNEG[n]

def select_num(bit, falsev, truev, name):
    # falsev,truev are finite constants.  result=falsev + bit*(truev-falsev).
    # For our output gates difference is positive <= 100. Multiplication by
    # bit is implemented as OR of `difference` copies would be huge; instead
    # exploit exact bit: exp(bit) is 1/e choice and derive a conditional via
    # condb, then use no-write semantics on dedicated output instructions.
    # Return a control b directly: condb(bit) is finite huge-negative when 0
    # and +inf when 1, so transform it to desired negative is awkward.
    raise RuntimeError('select_num placeholder')
# Decode each one-hot candidate to a numeric digit 1..9 for final float output.
digit_values=[]
for d in range(N):
    terms=[]
    for c in range(9):
        # c+1 times a 0/1 bit, using addition only.
        t=Q[d][c]
        for k in range(c): t=add_pos(t,Q[d][c],f'digitmul d{d} c{c} k{k}')
        terms.append(t)
    v=terms[0]
    for c,t in enumerate(terms[1:],1): v=add_pos(v,t,f'digitsum d{d} c{c}')
    digit_values.append(v)

# State cells are deliberately late in the round: all combinational logic above
# therefore sees the previous-round state.
state_map={}
for d in range(N):
    # Bootstrap one-hot depth D0=1, others 0.
    v=mux_init(dnew[d], d==0, ready, f'init D{d}')
    state_map[D[d]]=copy_nonneg(v,f'state D{d}')
for d in range(N):
    for c in range(10):
        # Every row starts at column 0.
        clue=int(PUZZLE[d]); initc=(clue-1 if clue else 0)
        v=mux_init(qnew[d][c], c==initc, ready, f'init Q{d}_{c}')
        state_map[Q[d][c]]=copy_nonneg(v,f'state Q{d}_{c}')
# INIT becomes zero after its first execution and stays there.
state_map[INIT]=copy_nonneg(ZERO,'state INIT=0')

# On the solution round, NaN in the first operand turns these into float output.
for d in range(N): emit(nanflag,digit_values[d],f'output cell {d}')
emit(nanflag,nanflag,'halt')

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

for a,b,c in lines:
    print(f'{a} {b}' + (f' # {c}' if c else ''))
