# Griglia comune del cuore: muscolo pieno, vasi, cavità. Usata da strati.py e papillari.py
import json,base64,numpy as np
from scipy import ndimage as nd
D=lambda s,t:np.frombuffer(base64.b64decode(s),t);b64=lambda a:base64.b64encode(a.tobytes()).decode()
def leggi(f):
    o=json.load(open(f));return {k:(D(a,'<i2').reshape(-1,3)/100.,D(b,'<u2').reshape(-1,3).astype(int)) for k,(a,b,*_) in o['p'].items()},o
def pieno(v,f,lo,n,h): # voxel interni: parità degli attraversamenti lungo z
    T=(v[f]-lo)/h+1e-4*np.array([.37,.61,0]);X=np.zeros((n[0],n[1],n[2]+1),np.int32)
    for t in T:
        a,b=np.ceil(t[:,:2].min(0)).astype(int),np.floor(t[:,:2].max(0)).astype(int);a=np.maximum(a,0);b=np.minimum(b,n[:2]-1)
        if (b<a).any(): continue
        i,j=np.mgrid[a[0]:b[0]+1,a[1]:b[1]+1];d1,d2=t[1]-t[0],t[2]-t[0];q=d1[0]*d2[1]-d1[1]*d2[0]
        if abs(q)<1e-12: continue
        x,y=i-t[0,0],j-t[0,1];u=(x*d2[1]-y*d2[0])/q;w=(d1[0]*y-d1[1]*x)/q;m=(u>=0)&(w>=0)&(u+w<=1)
        if m.any(): z=np.clip(np.ceil(t[0,2]+u*d1[2]+w*d2[2])[m],0,n[2]).astype(int);np.add.at(X,(i[m],j[m],z),1)
    return (np.cumsum(X,2)[:,:,:-1]%2)>0
def punti(v,f,passo): # campioni fitti della superficie, con il triangolo di provenienza
    T=v[f];a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2;m=np.maximum(1,np.ceil(a/passo**2*2)).astype(int);i=np.repeat(np.arange(len(f)),m);g=np.random.default_rng(1);u=g.random((len(i),2));s=u.sum(1)>1;u[s]=1-u[s]
    return np.vstack([T[i,0]+u[:,:1]*(T[i,1]-T[i,0])+u[:,1:]*(T[i,2]-T[i,0]),v]),np.r_[i,-np.ones(len(v),int)]
CAM=['heart_left_ventricle','heart_right_ventricle','interventricular_septum','left_cardiac_atrium','right_cardiac_atrium']
class Griglia:
    def __init__(s,P,h=.5,marg=8):
        A=np.vstack([P[k][0] for k in CAM]);s.h=h;s.lo=A.min(0)-marg;s.n=np.ceil((A.max(0)+marg-s.lo)/h).astype(int)
        s.muro=np.zeros(s.n,bool)
        for k in CAM: s.muro|=pieno(*P[k],s.lo,s.n,h)|s.segna(punti(*P[k],h*.8)[0])
        s.vasi=np.zeros(s.n,bool)
        for k in P:
            if k not in CAM and 'papill' not in k and k not in ('mitral_valve','tricuspid_valve'): s.vasi|=s.segna(punti(*P[k],h*.8)[0])
    def segna(s,p):
        i=np.round((p-s.lo)/s.h).astype(int);i=i[((i>=0)&(i<s.n)).all(1)];g=np.zeros(s.n,bool);g[tuple(i.T)]=1;return g
    def vedi(s): # quota di direzioni (26) in cui da un voxel si incontra una parete
        occ=s.muro|s.vasi;q=np.zeros(s.n,np.uint8)
        for d in np.ndindex(3,3,3):
            d=np.array(d)-1
            if not d.any(): continue
            ax=int(np.flatnonzero(d)[0]);sg=d[ax];O=np.moveaxis(occ,ax,0);r=[d[c] for c in range(3) if c!=ax];H=np.zeros_like(O);N=O.shape[0];z=range(N-2,-1,-1) if sg>0 else range(1,N)
            for i in z:
                y=O[i+sg]|H[i+sg];w=np.zeros_like(y);a=[slice(max(0,-x),y.shape[c]-max(0,x)) for c,x in enumerate(r)];b=[slice(max(0,x),y.shape[c]-max(0,-x)) for c,x in enumerate(r)];w[tuple(a)]=y[tuple(b)];H[i]=w
            q+=np.moveaxis(H,0,ax)
        return q/26.
    def a(s,p): return tuple(np.clip(np.round((np.atleast_2d(p)-s.lo)/s.h).astype(int),0,s.n-1).T)
SEMI=[[-37,3,-3],[-12,24,-32],[20,-15,8],[8,-18,32]]
def cavita(G,soglia=.74): # volume del sangue nelle quattro camere
    v=G.vedi();lib=~(G.muro|G.vasi);c=lib&(v>=soglia);ap=nd.distance_transform_edt(c)*G.h>1.6;l,_=nd.label(ap);k=set(l[G.a(np.array(SEMI,float))])-{0};m=np.isin(l,list(k));m=(nd.distance_transform_edt(~m)*G.h<=2.6)&c
    l,_=nd.label(m);k=set(l[G.a(np.array(SEMI,float))])-{0};return np.isin(l,list(k)),v
