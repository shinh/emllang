#!/usr/bin/env python3
lines=[]
ONE='ONE'; X='X'; S='S'; T='T'; RX='RX'; RT='RT'; S3='S3'; S5='S5'

def emit(a,b,c=''):
    i=len(lines); lines.append([a,b,c]); return i

def E(x,c='exp'):
    return emit(x,ONE,c)

# bootstrap (same family as count100_ascii_v3)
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

# exp(-1)
neg1=emit(ninf,e,'-1')
expneg1=E(neg1,'exp(-1)')

# exp(-10) approximation, retained for decimal decade state
u=emit(e,v2,'u for exp(-10), also Cx')
v=emit(u,A,'v for exp(-10)')
w=emit(e,v,'w for exp(-10)')
expneg10=emit(w,A,'approx exp(-10)')

# Common constants used by decimal formatter / gates
p=emit(one,em1,'p')
q=emit(e,e,'q')
r=emit(p,q,'r')
D0=emit(r,A,'D0=472.329...')
nlogD0=neglog(D0,'logD0:-log')
invD0=E(nlogD0,'logD0:inv')
logD0=neglog(invD0,'logD0')
expD0=E(D0,'expD0')
Cshift=emit(logD0,expA,'Cshift=D0-A=208.595...')
nlogCshift=neglog(Cshift,'logCshift:-log')
invCshift=E(nlogCshift,'logCshift:inv')
newline_seed=emit(em1,ee,'newline seed')
newline_b=emit(newline_seed,expA,'newline code')
cx0=emit(em1,e,'cx0')
Cx=emit(cx0,u,'Cx=94.424...')

# Exact-ish 2,3,4.  We only need 4 for the mod-5 calibration and halt gate.
two=emit(zero,expneg1,'2')
exp2=E(two,'exp(2)'); neg2=neglog(exp2,'-2'); expneg2=E(neg2,'exp(-2)')
three=emit(zero,expneg2,'3')
exp3=E(three,'exp(3)'); neg3=neglog(exp3,'-3'); expneg3=E(neg3,'exp(-3)')
four=emit(zero,expneg3,'4')
exp4=E(four,'exp(4)')

# mod-3 gate: d=X-S3 is 0,1,2. Construct gate=1 at d=2, <-256 otherwise.
harg2=emit(two,v2,'mod3 H2 arg')
C3=emit(harg2,e,'mod3 subtractor = H2-1')
expC3=E(C3,'exp mod3 subtractor')

# mod-5 gate: d=X-S5 is 0..4. Choose K5 so H(4) is moderate,
# then subtract H(4)-1. Again gate=1 at d=4, <-256 otherwise.
k5a=emit(em1,r,'K5 seed')
K5=emit(k5a,invD0,'K5=48.906...')
expK5=E(K5,'exp K5')
harg4=emit(four,expK5,'mod5 H4 arg')
C5=emit(harg4,e,'mod5 subtractor = H4-1')
expC5=E(C5,'exp mod5 subtractor')

# log(C) constants for conditional ASCII letters.  If hit gate g=1,
# b=g-C=1-C lands on the desired negative putc byte.  If not hit,
# g<-256 and b is safely <-256 (no-op).
# F: C ~=187.71
f1=emit(one,expneg1,'logC_F 1'); f2=emit(one,f1,'logC_F 2'); logCF=emit(em1,f2,'logC_F')
# i: C ~=152.25
i1=emit(v2,v2,'logC_i 1'); i2=emit(w,i1,'logC_i 2'); logCi=emit(nlogD0,i2,'logC_i')
# z: C ~=135.92
z1=emit(one,p,'logC_z 1'); logCz=emit(em1,z1,'logC_z')
# u: C ~=140.17
u1=emit(zero,A,'logC_u 1'); u2=emit(u1,one,'logC_u 2'); logCu=emit(neg1,u2,'logC_u')
# B: C ~=191.96
b1=emit(e,r,'logC_B 1'); b2=emit(one,b1,'logC_B 2'); b3=emit(nlogCshift,b2,'logC_B 3'); logCB=emit(b3,u,'logC_B')

# Decimal output constants after Fizz/Buzz suppression.
# ones: C ~=211.33; no-hit first term is e, so effective shift ~=208.61.
o1=emit(zero,Cshift,'logC_ones 1'); logCO=emit(o1,invCshift,'logC_ones')
# tens: C ~=211.81; includes leading-zero and Fizz/Buzz gating.
t1=emit(neg1,Cx,'logC_tens 1'); logCT=emit(t1,invCshift,'logC_tens')

# X at start of each round is n. RX caches 1/X.
logx=emit(ninf,RX,'logX old from reciprocal cache')

# --- mod 3 ---------------------------------------------------------------
expS3=E(S3,'exp S3 old')
d3=emit(logx,expS3,'d3=X-S3')
h3arg=emit(d3,v2,'mod3 hit arg')
gate3=emit(h3arg,expC3,'mod3 hit gate: 1 iff divisible by 3')
# State updates happen late in the round: on a hit, S3/S5 simply become X+1.

# --- mod 5 ---------------------------------------------------------------
expS5=E(S5,'exp S5 old')
d5=emit(logx,expS5,'d5=X-S5')
h5arg=emit(d5,expK5,'mod5 hit arg')
gate5=emit(h5arg,expC5,'mod5 hit gate: 1 iff divisible by 5')

# exp(gate) is shared by letter gating.  On hit it is e; otherwise tiny.
eg3=E(gate3,'exp gate3')
eg5=E(gate5,'exp gate5')

def conditional_b(gate, egate, logC, name):
    cminusg=emit(logC,egate,f'{name}: C-g')
    ecg=E(cminusg,f'{name}: exp(C-g)')
    return neglog(ecg,f'{name}: g-C')

def outb(b,name): emit(one,b,name)

# Fizz
bF=conditional_b(gate3,eg3,logCF,'F')
bi=conditional_b(gate3,eg3,logCi,'i')
bz3=conditional_b(gate3,eg3,logCz,'z/Fizz')
outb(bF,'putc F if fizz'); outb(bi,'putc i if fizz'); outb(bz3,'putc z if fizz'); outb(bz3,'putc z if fizz')
# Buzz
bB=conditional_b(gate5,eg5,logCB,'B')
bu=conditional_b(gate5,eg5,logCu,'u')
bz5=conditional_b(gate5,eg5,logCz,'z/Buzz')
outb(bB,'putc B if buzz'); outb(bu,'putc u if buzz'); outb(bz5,'putc z if buzz'); outb(bz5,'putc z if buzz')

# A smooth OR signal for numeric suppression.
# no hit: orsum ~=0, H=exp(orsum) ~=1.
# either hit: orsum >= e, H>=exp(e), so exp(H) is huge.
eeg5=E(eg5,'exp(exp gate5)')
neg_eg5=neglog(eeg5,'-exp(gate5)')
expneg_eg5=E(neg_eg5,'exp(-exp(gate5))')
orsum=emit(gate3,expneg_eg5,'exp(g3)+exp(g5)')
H=E(orsum,'numeric suppression H')

# --- decimal decade state, retained from count100_ascii_v3 --------------
expS=E(S,'expS old')
dpre=emit(logx,expS,'dpre=X-S')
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
nlogTnew=emit(ninf,T,'-logT new')
rt_idx=E(nlogTnew,'RT=1/T new')
logT=emit(ninf,rt_idx,'logT new from reciprocal')

# Tens digit value.  At n=100 this would be 10, but numeric output is
# suppressed by Buzz, so no wrap state is needed.
td=emit(logT,e,'tens digit=T-1')
etd=E(td,'exp(td)')
posT=emit(logCT,etd,'C_tens-td')
expposT=E(posT,'exp(C_tens-td)')
# lead is huge for one-digit n, small negative for two-digit n.
eT=E(T,'expT')
uT=emit(zero,eT,'1-T')
h1=E(uT,'lead h1'); h2=E(h1,'lead h2'); lead=emit(h2,A,'lead exponent')
# combine leading-zero suppression and Fizz/Buzz suppression: exp(lead)+H.
eH=E(H,'exp H')
negH=neglog(eH,'-H')
expnegH=E(negH,'exp(-H)')
comb=emit(lead,expnegH,'combined tens gate')
bten=emit(comb,expposT,'tens output code')
outb(bten,'putc tens if ordinary number')

# Increment X; update reciprocal cache; generate ones digit using new X/S.
x_idx=emit(logx,expneg1,'X state += 1')
nlogXnew=emit(ninf,X,'-logX new')
rx_idx=E(nlogXnew,'RX=1/X new')
logXnew=emit(ninf,rx_idx,'logX new from reciprocal')

# On a hit, next S3/S5 is exactly the already-incremented X.  Compensate
# log(gate), so tiny deviations of the hit gate from 1 do not accumulate.
ng3=neglog(gate3,'-log gate3'); invg3=E(ng3,'1/gate3')
s3p=emit(logXnew,invg3,'S3 target+loggate')
logs3p=logv(s3p,'log S3 adjusted')
s3_idx=emit(logs3p,gate3,'S3 state')
ng5=neglog(gate5,'-log gate5'); invg5=E(ng5,'1/gate5')
s5p=emit(logXnew,invg5,'S5 target+loggate')
logs5p=logv(s5p,'log S5 adjusted')
s5_idx=emit(logs5p,gate5,'S5 state')

expSnew=E(S,'expS new')
digit=emit(logXnew,expSnew,'ones digit = Xnew-Snew')
edigit=E(digit,'exp digit')
pos1=emit(logCO,edigit,'C_ones-digit')
exppos1=E(pos1,'exp(C_ones-digit)')
bone=emit(H,exppos1,'ones output code / fizzbuzz suppressed')
outb(bone,'putc ones if ordinary number')

# Every result line gets a newline, whether number/Fizz/Buzz/FizzBuzz.
outb(newline_b,'putc newline')

# Halt after n=100. T has just advanced to 11.  exp(exp(T-4))
# overflows only at T=11 (T=10 is still finite).
tm4=emit(logT,exp4,'T-4 for halt')
halt_h=E(tm4,'exp(T-4) for halt')
halt_inf=E(halt_h,'overflow at T=11')
halt_nan=emit(halt_inf,halt_inf,'NaN at T=11')
emit(halt_nan,halt_nan,'halt')

# patch symbolic refs
for row in lines:
    for j in (0,1):
        if row[j]==ONE: row[j]=one
        elif row[j]==X: row[j]=x_idx
        elif row[j]==S: row[j]=s_idx
        elif row[j]==T: row[j]=t_idx
        elif row[j]==RX: row[j]=rx_idx
        elif row[j]==RT: row[j]=rt_idx
        elif row[j]==S3: row[j]=s3_idx
        elif row[j]==S5: row[j]=s5_idx

for a,b,c in lines:
    print(f'{a} {b}' + (f' # {c}' if c else ''))
