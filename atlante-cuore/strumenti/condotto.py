# Sistema di conduzione come albero unico: fasci di fibre con calibro che si assottiglia e rete di Purkinje cresciuta sull'endocardio.
# Uso: node estrai.js dump.json && python3 condotto.py dump.json   (parte dai percorsi di build.py, riscrive CUORE.conduzione)
import json,re,sys,numpy as np
from scipy.spatial import cKDTree as KD
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra,connected_components
from scipy.ndimage import gaussian_filter1d as gf
rng=np.random.default_rng(11); D=json.load(open(sys.argv[1])); O=D['o']; A=lambda *x:np.array(x,float)
def load(k):
    v=np.array(O[k]['p']).reshape(-1,3);f=np.array(O[k]['f']).reshape(-1,3);n=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for i in range(3): np.add.at(n,f[:,i],c)
    return v,n/np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None],np.array(O[k]['cavo'])>127
LVv,LVn,LVc=load('heart_left_ventricle');RVv,RVn,RVc=load('heart_right_ventricle');Sv,Sn,Sc=load('interventricular_septum')
cL,cR=A(20,-15,8),A(6,-16,32); sL=((cL-Sv)*Sn).sum(1)>((cR-Sv)*Sn).sum(1)
class Endo:
    def __init__(s,v,n):
        s.v,s.n=v,n;s.t=KD(v);e=s.t.query_pairs(5.2,output_type='ndarray');e=e[(n[e[:,0]]*n[e[:,1]]).sum(1)>.1];w=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)
        w=(w+.02)**1.25*(1+.9*rng.random(len(w)));s.G=coo_matrix((np.r_[w,w],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(len(v),)*2).tocsr()
        _,l=connected_components(s.G);s.ok=l==np.bincount(l).argmax()
    def snap(s,p,off=.35,k=6): # proiezione morbida sulla superficie, appena dentro la cavità
        d,i=s.t.query(p,k=k);w=np.exp(-(d/2.2)**2)+1e-9;w/=w.sum(1)[:,None];q=(s.v[i]*w[...,None]).sum(1);n=(s.n[i]*w[...,None]).sum(1);n/=np.linalg.norm(n,axis=1)[:,None]
        return p-(((p-q)*n).sum(1)-off)[:,None]*n,n
EL=Endo(np.vstack([LVv[LVc],Sv[Sc&sL]]),np.vstack([LVn[LVc],Sn[Sc&sL]]));ER=Endo(np.vstack([RVv[RVc],Sv[Sc&~sL]]),np.vstack([RVn[RVc],Sn[Sc&~sL]]));print('endo',len(EL.v),len(ER.v))
def arc(p): return np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
def res(p,step=1.2,s=1.5,n=None):
    p=np.array(p,float);L=arc(p);k=np.r_[True,np.diff(L)>1e-6];p,L=p[k],L[k];n=n or max(5,int(L[-1]/step)+1);u=np.linspace(0,L[-1],n);q=np.stack([np.interp(u,L,p[:,i]) for i in range(3)],1)
    if s and n>4: a,b=q[0].copy(),q[-1].copy();m=np.linspace(0,1,n)[:,None];q=gf(q,s,axis=0,mode='nearest');q=q+(a-q[0])*(1-m)**3+(b-q[-1])*m**3
    return q
C0={}
for c in D['C']: C0.setdefault(c[0],[]).append((np.array(c[2]).reshape(-1,3),c[3]))
OUT=[]
def add(id,p,r,t0,t1,par=None):
    p=np.array(p);n=len(p);L=arc(p)/arc(p)[-1];OUT.append([id,np.round(np.interp(L,np.linspace(0,1,len(r)),r),3).tolist(),np.round(p,2).ravel().tolist(),np.round(t0+(t1-t0)*L,1).tolist()]+([par] if par else []))
def perp(p,n=None): # terna lungo il percorso: tangenziale alla parete e normale
    t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
    if n is None:
        n=np.zeros_like(p);r=A(.3,.5,.8)
        for i in range(len(p)): u=r-t[i]*(r@t[i]);u/=np.linalg.norm(u);n[i]=u;r=u
    b=np.cross(t,n);b/=np.linalg.norm(b,axis=1)[:,None];return b,np.cross(b,t)
def fascio(id,p,r,t0,t1,k,w,rf,par=None,n=None,turns=1.3,flat=.35): # corda centrale più k fibre che si intrecciano e si riuniscono ai capi
    add(id,p,r,t0,t1,par);b,m=perp(p,n);s=np.linspace(0,1,len(p));e=np.sin(np.pi*np.clip(s*1.02,0,1))**.6;rr=np.interp(s,np.linspace(0,1,len(r)),r)
    for i in range(k):
        f=2*np.pi*i/k+rng.random()*.5;a=f+turns*2*np.pi*s*(1 if i%2 else -1);d=(rr*.72+w*e*(.7+.5*rng.random()))
        q=p+b*(np.cos(a)*d*e)[:,None]+m*(np.sin(a)*(rr*.8+w*flat)*e)[:,None];add(id,q,[rf*1.1,rf,rf,rf*.7],t0,t1,par)
g=lambda k,i=0:C0[k][i]
# --- atri
san,_=g('SAN');d=san[-1]-san[0];d/=np.linalg.norm(d);san=res(np.vstack([san[0]-d*2.5,san,san[-1]+d*4]),.8,2);add('SAN',san,[.35,1.35,2.05,2.25,2.0,1.45,.95,.6,.25],0,4)
for j in range(5): # frange del nodo che si perdono nel miocardio
    i=int(len(san)*(.2+.14*j));b,m=perp(san);a=2*np.pi*j/5+.6;u=b[i]*np.cos(a)+m[i]*np.sin(a);q=san[i]+np.outer(np.linspace(.5,4.6,8),u*.8+d*.5*(1 if j%2 else -1));add('SAN',res(q,.7,1),[.55,.35,.12],2,5)
avn,tn=g('AVN');his,th=g('HIS');nei,te=g('NEI');nodo=res(np.vstack([avn[0]+(avn[0]-avn[-1])*.12,avn,his[1]]),.7,1.5)
ingr=[nodo[-3],nodo[2],nodo[0]]
for j in range(3):
    p,t=g('INT',j);k=KD(san).query(p[0])[1];q=res(np.vstack([san[k],p[3:-2],ingr[j]]),1.3,2.2);fascio('INT',q,[.62,.5,.42,.45,.6],2,45.8,3,.55,.24,'SAN')
bb,t=g('BB');bb=res(np.vstack([san[4],bb[2:]]),1.3,2);fascio('BB',bb,[.8,1.05,1.05,.9,.6,.3],6,45,6,.8,.33,'SAN',turns=.8)
b,m=perp(bb);dd=bb[-1]-bb[-6];dd/=np.linalg.norm(dd)
LAv=np.array(O['left_cardiac_atrium']['p']).reshape(-1,3);LAc=np.array(O['left_cardiac_atrium']['cavo'])>127;LK=KD(LAv[~LAc])
for a in(-1,-.35,.35,1): # si apre a ventaglio sul tetto dell'atrio sinistro
    q=[bb[-7]]
    for s in range(1,9): x=bb[-7]+dd*s*2.6+b[-7]*a*s*1.5;q.append(LAv[~LAc][LK.query(x,k=5)[1]].mean(0))
    add('BB',res(q,1.3,2),[.5,.36,.24,.1],38,47)
add('AVN',nodo,[.4,1.25,1.95,2.2,2.05,1.6,1.2,1.05],45.8,119.8)
b,m=perp(nodo)
for j in range(6):
    a=2*np.pi*j/6;i0,i1=1,len(nodo)-1;s=np.linspace(0,1,i1-i0);R=np.interp(s,[0,.4,1],[1.3,2.15,.95]);x=a+2.2*s;q=nodo[i0:i1]+b[i0:i1]*(np.cos(x)*R)[:,None]+m[i0:i1]*(np.sin(x)*R)[:,None];add('AVN',q,[.2,.34,.34,.25],45.8,119.8)
fascio('NEI',res(np.vstack([nodo[3],nei[1:]]),.9,1.5),[1.35,1.0,.75,.5,.18],41.8,49.8,3,.35,.26,'AVN',turns=.7)
lbb,_=g('LBB');rbb,_=g('RBB');mb,_=g('MB')
hp=res(np.vstack([nodo[-2],his[1:]]),.9,1.5);fascio('HIS',hp,[1.05,1.0,1.0,1.1,1.15],119.8,131.8,5,.12,.34,'AVN',turns=.9)
# --- branca sinistra: lamina di fibre che si apre a ventaglio
laf,lsf,lpf=g('LAF')[0],g('LSF')[0],g('LPF')[0];tB,tF=131.8,143.8
def parete(E,p,k0=3,off=.4): # appoggia il percorso all'endocardio, lasciando libero il primo tratto
    q=p.copy();m=np.clip(np.arange(len(p))/max(1,k0),0,1)[:,None]
    for _ in range(4): q=gf(q,1.2,axis=0,mode='nearest');z,n=E.snap(q,off);q=p*(1-m)+z*m if _==0 else q*(1-m)+z*m
    q[0]=p[0];return q,n
L0,nL=parete(EL,res(np.vstack([hp[-2],lbb[1:]]),1.0,1.5),6);add('LBB',L0,[1.1,1.15,1.05,.9,.8],tB,tF,'HIS')
F={}
for id,p,r,t1 in(('LAF',laf,[.8,.72,.62,.5,.36],170.8),('LSF',lsf,[.7,.58,.45,.3],167.8),('LPF',lpf,[.95,.86,.74,.58,.4],172.8)):
    q,n=parete(EL,res(np.vstack([L0[-2],p[2:]]),1.2,2.2),2);F[id]=q;fascio(id,q,r,tF,t1,4,.75,.26,'LBB',n,turns=1.1,flat=.1)
b,m=perp(L0,nL)
for i,a in enumerate(np.linspace(-1,1,9)): # fibre della lamina: dal His al ventaglio, ciascuna finisce su un fascicolo o tra due
    s=np.linspace(0,1,len(L0));end=[(F['LAF'],F['LSF']),(F['LSF'],F['LPF'])][int(a>0)];k=abs(a);J=9;mixp=(end[0][3:3+J]*(k if a<=0 else 1-k)+end[1][3:3+J]*(1-k if a<=0 else k))
    dirn=np.sign(((F['LAF'][6]-F['LPF'][6])@b[-1]));q=np.vstack([L0[1:]+b[1:]*(-a*dirn*2.1*s[1:]**1.2)[:,None],mixp]);z,_=parete(EL,res(q,1.1,2.4),6,.35);add('LBB',z,[.42,.4,.34,.26,.12],tB,tF+4,'HIS')
R0,nR=parete(ER,res(np.vstack([hp[-2],rbb[1:]]),1.1,1.8),9,.25);fascio('RBB',R0,[1.05,.85,.78,.74,.74],131.8,167.8,3,.05,.24,'HIS',nR)
mb=res(np.vstack([R0[-2],mb[1:]]),1.0,1.5);fascio('MB',mb,[.76,.8,.72,.55,.4],167.8,177.8,3,.12,.26,'RBB')
# --- rete di Purkinje: percorsi minimi sull'endocardio, uniti in un solo albero per ventricolo
def rete(E,src,targets,rmax,t_ms):
    P=np.vstack([s[0] for s in src]);T0=np.concatenate([s[1] for s in src]);R0=np.concatenate([s[2] for s in src]);PA=sum([[s[3]]*len(s[0]) for s in src],[]);nE=len(E.v)
    d,i=E.t.query(P,k=4);G=E.G.tocoo();r=np.r_[G.row,np.repeat(np.arange(len(P))+nE,4)];c=np.r_[G.col,i.ravel()];w=np.r_[G.data,d.ravel()+.5];n=nE+len(P)
    r=np.r_[r,np.full(len(P),n)];c=np.r_[c,np.arange(len(P))+nE];w=np.r_[w,np.concatenate([s[4] for s in src])+.01];M=coo_matrix((np.r_[w],(r,c)),(n+1,n+1)).tocsr();_,pr=dijkstra(M,indices=n,return_predecessors=True)
    ch={};use={}
    for t in targets:
        a=t
        while a<nE and a not in use: use[a]=0;b=pr[a];ch.setdefault(b,[]).append(a);a=b
        a=t
        while a!=n and a>=0: use[a]=use.get(a,0)+1;a=pr[a]
    X={a:(E.v[a] if a<nE else P[a-nE]).copy() for a in use};par={a:pr[a] for a in use if a<nE};N=[a for a in use if a<nE]
    for _ in range(7): # leviga sull'albero e torna alla superficie
        Y={}
        for a in N: q=[X[par[a]]]+[X[z] for z in ch.get(a,[])];Y[a]=X[a]*.45+np.mean(q,0)*.55 if ch.get(a) else X[a]*.8+X[par[a]]*.2
        Z,_=E.snap(np.array([Y[a] for a in N]),.3,8)
        for a,z in zip(N,Z): X[a]=z
    rad=lambda a:max(.17,rmax*min(1,(use[a]/20))**.4);ends=0
    def catena(a,b):
        nonlocal ends
        q=[a,b]
        while len(ch.get(q[-1],[]))==1: q.append(ch[q[-1]][0])
        root=a>=nE;p=res(np.array([X[z] for z in q]),1.6,.9);r0=min(R0[a-nE]*.8,rad(b)*1.5) if root else rad(a);tip=not ch.get(q[-1]);r1=.07 if tip else rad(q[-1]);t0=T0[a-nE] if root else tm[a];L=arc(p)[-1];t1=t0+L/3.
        OUT.append(['PKJ',np.round(np.interp(np.linspace(0,1,len(p)),[0,.25,1],[r0,rad(b),r1]),3).tolist(),np.round(p,2).ravel().tolist(),np.round(np.linspace(t0,t1,len(p)),1).tolist()]+([PA[a-nE]] if root else []))
        for z in q[1:]: tm[z]=t1
        for z in ch.get(q[-1],[]): catena(q[-1],z)
    tm={}
    for a in [a for a in use if a>=nE]:
        for z in ch.get(a,[]): catena(a,z)
    return len(targets)
def bersagli(E,ok,dist):
    I=np.where(E.ok&ok)[0];rng.shuffle(I);o=[]
    for i in I:
        if all(np.linalg.norm(E.v[i]-E.v[j])>dist for j in o): o.append(i)
    return o
base,apex=A(3,3,-22),A(35,-38,42);ax=lambda p:((p-base)@(apex-base))/((apex-base)@(apex-base));tV=165
def sor(p,t0,t1,r,par,a,c0): s=np.linspace(0,1,len(p));k=s>=a;return p[k],(t0+(t1-t0)*s)[k],np.full(k.sum(),r),par,c0*(1-s[k])
sys.setrecursionlimit(20000)
nl=rete(EL,[sor(F['LAF'],143.8,170.8,.45,'LAF',.45,9),sor(F['LSF'],143.8,167.8,.4,'LSF',.45,7),sor(F['LPF'],143.8,172.8,.5,'LPF',.4,9)],bersagli(EL,(ax(EL.v)>.3)&(ax(EL.v)<1.02),4.9),.52,0)
nr=rete(ER,[sor(mb,167.8,177.8,.45,'MB',.5,5),sor(R0,131.8,167.8,.5,'RBB',.8,8)],bersagli(ER,(ER.v[:,1]<6)&(ax(ER.v)>.12),8),.5,0)
print('bersagli',nl,nr,'pezzi',len(OUT),'punti',sum(len(o[1]) for o in OUT))
F_='../dati-conduzione.js';J=open(F_).read();J=re.sub(r'CUORE\.conduzione=\[.*?\];\n',lambda m:'CUORE.conduzione='+json.dumps(OUT,separators=(',',':'))+';\n',J,count=1,flags=re.S);open(F_,'w').write(J);print('kB',len(J)//1024)
