#!/usr/bin/env python3
lines=[]
ONE='ONE'; X='X'; S='S'; T='T'; RX='RX'; RT='RT'

def emit(a,b,c=''):
    i=len(lines); lines.append([a,b,c]); return i

def E(x,c='exp'):
    return emit(x,ONE,c)

# bootstrap
e=emit(ONE,ONE,'e')
em1=emit(ONE,e,'e-1')
v2=emit(em1,ONE,'v2=exp(e-1)')
A=emit(v2,ONE,'A=exp(v2)=263.734...')
ee=emit(e,ONE,'exp(e)')
zero=emit(ONE,ee,'0')
pinf=emit(ONE,zero,'+inf')
ninf=emit(ONE,pinf,'-inf')
expA=emit(A,ONE,'exp(A)')
negA=emit(ninf,expA,'-A (<-256)')
one=emit(ONE,negA,'constant 1 / no-op'); lines[one][0]=one

def neglog(x,c='-log'): return emit(ninf,x,c)
def logv(x,c='log'):
    nl=neglog(x,c+':-log'); inv=E(nl,c+':inv'); return neglog(inv,c)
def inc(x,c='inc'):
    ex=E(x,c+':exp'); nx=neglog(ex,c+':neg'); enx=E(nx,c+':expneg'); return emit(zero,enx,c)

# exp(-1)
neg1=emit(ninf,e,'-1')
expneg1=E(neg1,'exp(-1)')

# exp(-10) approximately, 4 EMLs; -log(value)=9.9994...
u=emit(e,v2,'u for exp(-10), also Cx')
v=emit(u,A,'v for exp(-10)')
w=emit(e,v,'w for exp(-10)')
expneg10=emit(w,A,'approx exp(-10)')

# D0 ~= 472.33 and relatives. D0 is useful as a steep-gate subtractor.
p=emit(one,em1,'p')
q=emit(e,e,'q')
r=emit(p,q,'r')
D0=emit(r,A,'D0=472.329...')
logD0=logv(D0,'logD0')
D1=emit(logD0,e,'D1=D0-1')
expD0=E(D0,'expD0')
expD1=E(D1,'expD1')
Cshift=emit(logD0,expA,'Cshift=D0-A=208.595...')
logCshift=logv(Cshift,'logCshift')
# Dgate = D0-v2, for the end gate
Dgate=emit(logD0,A,'Dgate=D0-v2')
expDgate=E(Dgate,'expDgate')

# newline b around -246
newline_seed=emit(em1,ee,'newline seed')
newline_b=emit(newline_seed,expA,'newline code')

# Cx ~=94.424, sharing u above.  exp(X-Cx) is ~264 at X=100.
cx0=emit(em1,e,'cx0')
Cx=emit(cx0,u,'Cx=94.424...')
expCx=E(Cx,'expCx')

# Cend ~=4.76356. Together with Dgate it crosses from <-256 at T=10
# to positive at T=11.
ce0=emit(em1,ee,'cend0')
ce1=emit(one,ce0,'cend1')
Cend=emit(ce1,em1,'Cend=4.76356...')
expCend=E(Cend,'expCend')

# old X and S: dpre=X-S, 0..9 (small drift in S is tolerated)
logx=emit(ninf,RX,'logX old from reciprocal cache')
expS=E(S,'expS old')
dpre=emit(logx,expS,'dpre=X-S')
# gate = exp(dpre-e)-D0.  dpre<=8 => <-256; dpre~=9 => positive.
ed=E(dpre,'exp(dpre)')
eminusd=emit(one,ed,'e-dpre')
e_eminusd=E(eminusd,'exp(e-dpre)')
dminuse=emit(ninf,e_eminusd,'dpre-e')
gate=emit(dminuse,expD0,'boundary gate')
ngate=neglog(gate,'-log(boundary gate)')
invgate=E(ngate,'1/boundary_gate')

def gated_add(state, expnegk, name, ls=None):
    if ls is None: ls=logv(state,f'{name}:log old')
    y=emit(ls,expnegk,f'{name}:target')
    ly=logv(y,f'{name}:log target')
    yp=emit(ly,invgate,f'{name}:target+loggate')
    lyp=logv(yp,f'{name}:log adjusted')
    return emit(lyp,gate,f'{name} state')

s_idx=gated_add(S,expneg10,'S+~10')
logTold=emit(ninf,RT,'logT old from reciprocal cache')
t_idx=gated_add(T,expneg1,'T+1',logTold)
# update reciprocal T cache; its initial value 1 is already correct for T=1
nlogTnew=emit(ninf,T,'-logT new')
rt_idx=E(nlogTnew,'RT=1/T new')
# T after update is 1..11.
logT=emit(ninf,rt_idx,'logT new from reciprocal')
# endgate = exp(T-Cend)-Dgate. T<=10 => <-256; T=11 => positive.
tmc=emit(logT,expCend,'T-Cend')
endgate=emit(tmc,expDgate,'end gate')
# R stays 1 until end; at T=11 it becomes ~11.37.  This wraps tens 10 -> 0.
R=emit(e,endgate,'tens wrap state')

# Prefix '1' only at X=100.
xmc=emit(logx,expCx,'X-Cx')
b100_1=emit(xmc,expD1,"special '1' code")
emit(one,b100_1,"putc special '1'")

# Tens: digit-like value td=T-R. Normally T-1; at 100 approximately 0.
expR=E(R,'expR')
td=emit(logT,expR,'tens digit-ish')
etd=E(td,'exp(td)')
pos=emit(logCshift,etd,'Cshift-td')
exppos=E(pos,'exp(Cshift-td)')
# leading-zero suppression: huge at T=1, tiny thereafter.
eT=E(T,'expT')
uT=emit(zero,eT,'1-T')
h1=E(uT,'lead h1')
h2=E(h1,'lead h2')
lead=emit(h2,A,'lead exponent')  # subtract v2 because log(A)=v2
bten=emit(lead,exppos,'tens output code')
emit(one,bten,'putc tens')

# Increment X directly because logX is already available.
x_idx=emit(logx,expneg1,'X state += 1')
# Maintain RX=1/X.  Before its first execution it is initially 1, which is
# exactly the reciprocal of the initial X=1.
nlogXnew=emit(ninf,X,'-logX new')
rx_idx=E(nlogXnew,'RX=1/X new')
logXnew=emit(ninf,rx_idx,'logX new from reciprocal')

expSnew=E(S,'expS new')
digit=emit(logXnew,expSnew,'ones digit = Xnew-Snew')
edigit=E(digit,'exp digit')
pos1=emit(logCshift,edigit,'Cshift-digit')
exppos1=E(pos1,'exp(Cshift-digit)')
bone=emit(ninf,exppos1,'digit-Cshift')
emit(one,bone,'putc ones')

emit(one,newline_b,'putc newline')

# Halt at 100 after newline.  endgate is negative before then, so h is held at 1.
h=emit(pinf,endgate,'halt inf at 100')
n=emit(h,h,'halt nan at 100')
emit(n,n,'halt')

# patch refs
for row in lines:
    for j in (0,1):
        if row[j]==ONE: row[j]=one
        elif row[j]==X: row[j]=x_idx
        elif row[j]==S: row[j]=s_idx
        elif row[j]==T: row[j]=t_idx
        elif row[j]==RX: row[j]=rx_idx
        elif row[j]==RT: row[j]=rt_idx

for a,b,c in lines:
    print(f'{a} {b}' + (f' # {c}' if c else ''))
