# Ogni pezzo separato di ogni struttura deve toccare un'altra struttura. Uso: node lembi-leggi.js dopo tutto > raw.json && python3 contatti.py raw.json
import sys,json,trimesh
from griglia import *
from scipy.spatial import cKDTree
import scipy.sparse as sp,scipy.sparse.csgraph as cg
o=json.load(open(sys.argv[1]));N=[];C=[]
for k,r in o['p'].items():
    v=D(r[0],'<i2').reshape(-1,3)/100.;f=D(r[1],'<u2').reshape(-1,3).astype(int);u,i=np.unique(v.round(2),axis=0,return_inverse=True);i=i.ravel();f=i[f];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    e=np.vstack([f[:,:2],f[:,1:]]);_,l=cg.connected_components(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(u),)*2),directed=False)
    for c in np.unique(l[f[:,0]]): q=f[l[f[:,0]]==c];N.append((k,len(q)));C.append(punti(u,q,.6)[0].astype(np.float32))
A=np.vstack(C);I=np.concatenate([np.full(len(c),i) for i,c in enumerate(C)]);sos=0;print('strutture',len(o['p']),'pezzi',len(C),'punti',len(A))
bb=np.array([[c.min(0),c.max(0)] for c in C]);T=[cKDTree(c) for c in C]
for i,c in enumerate(C):
    if len(c)>60000: c=c[::4]
    m=9.;chi=''
    for j in range(len(C)):
        if i==j or (bb[i,0]-bb[j,1]>m).any() or (bb[j,0]-bb[i,1]>m).any(): continue
        d=T[j].query(c if len(c)<9000 else c[::len(c)//9000+1],distance_upper_bound=m)[0].min()
        if d<m: m=d;chi=N[j][0]
        if m<.35: break
    if m>.8: sos+=1;print('SOSPESO %-45s triangoli %5d  distanza %.1f da %s  centro'%(*N[i],m,chi),c.mean(0).round())
print('pezzi sospesi',sos)
