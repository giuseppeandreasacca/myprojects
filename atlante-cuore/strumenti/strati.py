# Endocardio ed epicardio come rivestimenti continui: la superficie del sangue e quella del cuore pieno, non ritagli delle singole camere.
# Uso: node lembi-leggi.js > raw.json && python3 strati.py raw.json   (scrive ../dati-strati.js)
import sys,trimesh,fast_simplification as fs
from griglia import *
from scipy.spatial import cKDTree
import scipy.sparse as sp,scipy.sparse.csgraph
from scipy.sparse.linalg import spsolve
from skimage.measure import marching_cubes
P,_=leggi(sys.argv[1]);G=Griglia(P);h=G.h;cav,ved=cavita(G);print('sangue mL',round(cav.sum()*h**3/1000))
Q=[];QN=[];QT=[]
for c,k in enumerate(CAM):
    v,f=P[k];p,t=punti(v,f,.35);m=t>=0;p,t=p[m],t[m];T=v[f[t]];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);Q.append(p);QN.append(n/np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None]);QT.append(np.full(len(p),c))
Q=np.vstack(Q);QN=np.vstack(QN);QT=np.concatenate(QT);KQ=cKDTree(Q);KV=[cKDTree(P[k][0]) for k in CAM]
def vicini(f,n):
    e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);return np.unique(np.sort(e,1),axis=0)
def media(x,e,n,giri,k=.5):
    for _ in range(giri):
        s=np.zeros_like(x);c=np.zeros(n);np.add.at(s,e[:,0],x[e[:,1]]);np.add.at(s,e[:,1],x[e[:,0]]);np.add.at(c,e.ravel(),1);x=x*(1-k)+k*s/np.maximum(c,1).reshape(-1,*[1]*(x.ndim-1))
    return x
VENE=[k for k in P if 'vena_cava' in k or 'pulmonary_vein' in k]
LIV=0.
def uniti(v,fn,e,soglia): # niente pezzi staccati e niente bucherelli: contano solo le zone grandi
    for segno,minimo in ((1,800),(-1,60)):
        on=fn*segno>0;ee=e[on[e].all(1)];_,l=sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(ee)),(ee[:,0],ee[:,1])),shape=(len(v),)*2),directed=False);c=np.bincount(l);via=on&(c[l]<minimo);fn=np.where(via,-.15*segno,fn)
    return fn
def bocche(v,fn,e,nome): # allo sbocco di ogni vena il rivestimento finisce con una bocca netta, non dove la parete dell'atrio si sfrangia
    for k in VENE:
        p,o,a,R=SB[k];s=(v-o)@a;c0=o;q=0.;d=np.linalg.norm((v-o)-np.outer(s,a),axis=1)
        kv=cKDTree(p).query(v)[0];o=c0+a*q;D=np.linalg.norm(v-o,axis=1);vena=((kv<4)|(d<1.4*R)|(('superior' in k)&(d<2*R)&(s>9)))&(s>4);B=2*R+5;atrio=(D>B)&~vena;lib=~vena&~atrio
        # campo armonico: -1 sulla vena, +1 sull'atrio. La sua linea di zero è un anello solo
        n=len(v);A=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr();gr=np.asarray(A.sum(1)).ravel();x=np.where(vena,-1.,1.);l=np.where(lib)[0];K=(sp.diags(gr)-A)[l];x[l]=spsolve((K[:,l]+sp.eye(len(l))*1e-6).tocsc(),-K[:,~lib]@x[~lib])
        x=np.clip(x*3+LIV,-1,1);riempi=lib&((kv<2.5)|(d<1.6*R));fn=np.where(riempi,x,np.minimum(fn,x));print(nome,k,'raggio %.1f'%R,'vertici di vena',int(vena.sum()))
    return fn
def cerchio(y): # cerchio ai minimi quadrati, va bene anche con mezzo giro
    A=np.c_[2*y,np.ones(len(y))];x=np.linalg.lstsq(A,(y**2).sum(1),rcond=None)[0];return x[:2],np.sqrt(max(x[2]+x[0]**2+x[1]**2,0))
def sbocco(k): # centro, asse e raggio allo sbocco, e il lume della vena aggiunto al sangue
    p=punti(*P[k],.6)[0];dp=KQ.query(p)[0];a=p[dp>4].mean(0)-p[dp<1.5].mean(0);a/=np.linalg.norm(a)
    for _ in range(2):
        u=np.cross(a,[.3,.5,.81]);u/=np.linalg.norm(u);w=np.cross(a,u);s=p@a;F=[]
        for x in np.arange(s.min()+1,min(s.min()+45,s.max()-1),1.):
            y=p[np.abs(s-x)<1.2]
            if len(y)<40: continue
            y2=np.c_[y@u,y@w];c,R=cerchio(y2);z=y2-c;g=len(set((np.arctan2(z[:,1],z[:,0])*4).astype(int)))/26;F.append((x,*c,R,g))
        F=np.array(F);b=F[F[:,4]>.5];b=b[b[:,0]<b[0,0]+16];c=b[:,1:3];l=[np.polyfit(b[:,0],c[:,i],1)[0] for i in (0,1)];a=a+l[0]*u+l[1]*w;a/=np.linalg.norm(a)
    u=np.cross(a,[.3,.5,.81]);u/=np.linalg.norm(u);w=np.cross(a,u);x,c1,c2,R,g=b[0];R=np.median(b[:6,3]);R=min(R,np.quantile(np.linalg.norm(np.ptp(np.c_[p@u,p@w],axis=0)),1)/2);o=a*x+u*c1+w*c2;print(k,'sbocco',o.round(),'asse',a.round(2),'raggio %.1f giro %.2f'%(R,g))
    X=np.argwhere(~G.muro&~cav&~G.vasi&(np.abs(np.stack(np.meshgrid(*[np.arange(n) for n in cav.shape],indexing='ij'),-1)*h+G.lo-o).max(-1)<R+16));Y=X*h+G.lo;s=(Y-o)@a;d=np.linalg.norm((Y-o)-np.outer(s,a),axis=1);m=(s>-1)&(s<13)&(d<R+.3);cav[tuple(X[m].T)]=1
    return p,o,a,R
SB={k:sbocco(k) for k in P if 'vena_cava' in k or 'pulmonary_vein' in k}
def pelle(vol,verso,bersaglio,soglia,nome): # superficie liscia del volume, appoggiata alla parete vera
    F=nd.gaussian_filter(vol.astype(np.float32),.9);v,f,_,_=marching_cubes(F,.5);v=v*h+G.lo;m=trimesh.Trimesh(v,f);trimesh.smoothing.filter_taubin(m,iterations=8)
    v,f=fs.simplify(np.array(m.vertices,np.float32),np.array(m.faces),target_count=bersaglio);m=trimesh.Trimesh(v,f);m.fix_normals()
    if m.volume<0: m.invert()
    if verso<0: m.invert() # le normali guardano fuori dalla parete: verso il sangue per l'endocardio
    v,f=np.array(m.vertices),np.array(m.faces);e=vicini(f,len(v));N=np.array(m.vertex_normals)
    d,i=KQ.query(v,k=12);ok=(QN[i]*N[:,None]).sum(2)>.2;j=np.where(ok.any(1),ok.argmax(1),0);r=np.arange(len(v));d1=np.where(ok.any(1),d[r,j],9);tgt=Q[i[r,j]]
    s=np.where(d1<1.5,1,0)[:,None]*(tgt-v);s=media(s,e,len(v),2);v=v+s
    dm=KQ.query(v)[0];fn=np.clip((soglia-dm)/soglia,-1,1);fn=media(fn,e,len(v),16);fn=bocche(v,fn,e,nome);fn=uniti(v,fn,e,soglia);q=QT[KQ.query(v)[1]]
    # a quale camera appartiene ogni triangolo: maggioranza, ripulita dalle isole
    gr=[x for x in trimesh.graph.connected_components(vicini(f,0)) if len(x)>1000];ten=np.zeros(len(v),bool);ten[np.concatenate(gr)]=1;f=f[ten[f[:,0]]] # via le sacche isolate dentro la parete
    L=np.eye(5)[q];L=media(L,e,len(v),10);v,f,fn,L,tk,N=dividi(v,f,fn,L,N)
    vivi=(fn[f]>0).any(1);f,tk=f[vivi],tk[vivi];out={}
    for c,k in enumerate(CAM):
        t=f[tk==c]
        if len(t)<40: continue
        u,inv=np.unique(t,return_inverse=True);p=v[u];dd,ii=KV[c].query(p,k=2);w=dd[:,0]/np.maximum(dd.sum(1),1e-6)
        out[k]=[b64((p*100).round().astype('<i2')),b64(inv.reshape(-1,3).astype('<u2')),b64((np.clip(NM(v,f,u),-1,1)*127).round().astype('i1')),b64((fn[u]*127).round().astype('i1')),b64(ii.astype('<u2')),b64((w*255).round().astype('u1'))]
        print(nome,k,len(u),len(t))
    dq=KQ.query(v[fn>.2])[0];print(nome,'distanza dalla parete: mediana %.2f, 99%% %.2f'%(np.median(dq),np.quantile(dq,.99)),'pezzi',[len(x) for x in sorted(trimesh.graph.connected_components(vicini(f,0)),key=len)[::-1][:6]])
    return out
def dividi(v,f,fn,L,N): # il confine fra due camere passa dentro i triangoli: linea liscia, non a zigzag
    q=L.argmax(1);V=list(v);Fn=list(fn);LL=list(L);NN=list(N);F=[];K=[];M={}
    def taglio(a,b):
        k=(min(a,b),max(a,b))
        if k not in M:
            x=L[a,q[a]]-L[a,q[b]];y=L[b,q[b]]-L[b,q[a]];w=np.clip(x/max(x+y,1e-9),.02,.98);M[k]=len(V)
            for A in (V,Fn,LL,NN): A.append(A[a]*(1-w)+A[b]*w)
        return M[k]
    for t in f:
        c=q[t]
        if c[0]==c[1]==c[2]: F.append(t);K.append(c[0]);continue
        if len(set(c))==3: F.append(t);K.append(c[0]);continue
        i=[j for j in range(3) if c[j]!=c[(j+1)%3] and c[j]!=c[(j+2)%3]][0];a,b,d=t[i],t[(i+1)%3],t[(i+2)%3];x,y=taglio(a,b),taglio(a,d)
        F+=[[a,x,y],[x,b,d],[x,d,y]];K+=[c[i],q[b],q[b]]
    return np.array(V),np.array(F),np.array(Fn),np.array(LL),np.array(K),np.array(NN)
def NM(v,f,u):
    n=np.array(trimesh.Trimesh(v,f,process=False).vertex_normals);return n[u]
endo=pelle(cav,-1,44000,1.5,'endocardio')
# epicardio: muscolo e sangue insieme, con le fessure fra le camere chiuse
s=G.muro|cav;r=1.8;c=nd.distance_transform_edt(~s)*h<=r;c=nd.distance_transform_edt(c)*h>r;c|=s;l,_=nd.label(~c);c=l!=l[0,0,0];l,_=nd.label(c);c=l==np.bincount(l.ravel())[1:].argmax()+1
epi=pelle(c,1,26000,1.3,'epicardio')
open('../dati-strati.js','w').write('// Endocardio ed epicardio continui, ricavati dalla geometria HuBMAP/HRA (CC BY 4.0). Generato da strumenti/strati.py\nCUORE.strati='+json.dumps({'endo':endo,'epi':epi},separators=(',',':'))+';\n')
