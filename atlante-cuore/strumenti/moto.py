# Grasso epicardico nei solchi (schematico), facce endo/epicardiche e movimento dei lembi valvolari (simulato).
import pickle,numpy as np,trimesh,base64,json
from scipy.spatial import cKDTree as T
from scipy import ndimage as nd
from skimage.measure import marching_cubes
import fast_simplification as fs
P=pickle.load(open('partsm.pkl','rb'));rng=np.random.default_rng(3)
CAM=['left_cardiac_atrium','right_cardiac_atrium','heart_right_ventricle','heart_left_ventricle','interventricular_septum']
COR=[k for k in P if 'coronary' in k or 'descending_artery' in k or 'cardiac_vein' in k or 'marginal' in k]
VAS=[k for k in P if k not in CAM and k not in COR and 'papill' not in k]
def pts(k,s=.7):
    v,f=P[k];m=trimesh.Trimesh(v,f,process=False);return np.vstack([v,trimesh.sample.sample_surface(m,int(m.area/s**2*1.5),seed=1)[0]])
lo=np.array([-80,-68,-80.]);h=1.0;n=np.array([160,150,150])
def grid(ps):
    g=np.zeros(n,bool);i=np.round((ps-lo)/h).astype(int);i=i[((i>=0)&(i<n)).all(1)];g[tuple(i.T)]=1;return g
dist=lambda g:nd.distance_transform_edt(~g)*h
gA,gV=grid(np.vstack([pts(k) for k in CAM[:2]])),grid(np.vstack([pts(k) for k in CAM[2:]]))
gS=grid(np.vstack([pts(k) for k in VAS]));gC=grid(np.vstack([pts(k,.5) for k in COR]))
W=gA|gV|gS|gC
X=np.stack(np.meshgrid(*[lo[i]+h*np.arange(n[i]) for i in range(3)],indexing='ij'),-1)
blk=np.zeros(n,bool)
for k in VAS: # tappi sui tronchi tagliati, per non riempire i lumi
    if 'valve' in k: continue
    v=P[k][0];d=np.linalg.norm(v-[-5,0,-5],axis=1);w=v[d>np.quantile(d,.93)];c=w.mean(0);r=min(np.linalg.norm(w-c,axis=1).max()+1.5,16)
    blk|=((X-c)**2).sum(-1)<r*r
    g=grid(pts(k));blk|=nd.distance_transform_edt(dist(g)<12)*h>12   # lumi pieni
blk|=X[...,1]>62
def flood(b):
    l,_=nd.label(~b);return l==l[2,2,2]
gP=grid(np.vstack([pts(k) for k in P if 'papill' in k]));dT=dist(W|gP);CV=[[-37,3,-3],[-12,24,-32],[20,-15,8],[8,-18,32]]
for th in (1.3,1.8,2.3,2.8,3.3,4): # la più piccola tenuta che separa le cavità dall'esterno
    out=flood((dT<th)|blk);k_=[bool(out[tuple(np.round((np.array(p)-lo)/h).astype(int))]) for p in CV];print('tenuta',th,k_)
    if not any(k_): break
assert not any(k_),'le cavità comunicano con l\'esterno'
# ---- coronarie e vene: calibri realistici sui tronchi segmentati, rami aggiunti (schematici)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
r2=np.random.default_rng(5);VN=lambda v,f:np.array(trimesh.Trimesh(v,f,process=False).vertex_normals)
def ext(k,q=(2.5,3.5,5)):
    v,f=P[k];N=VN(v,f);s=np.zeros(len(v))
    for d in q: s+=out[tuple(np.clip(np.round((v+N*d-lo)/h).astype(int),0,n-1).T)]
    return v[s>=2],N[s>=2]
def surf(ks):
    a=[ext(k) for k in ks];return np.vstack([x[0] for x in a]),np.vstack([x[1] for x in a])
SV,SN=surf(['heart_left_ventricle','heart_right_ventricle','interventricular_septum']);tV=T(SV);AV=P['aortic_valve'][0].mean(0);CR=np.array([-17,-15,-22.])
def gra(v,link,nz=.8):
    e=T(v).query_pairs(link,output_type='ndarray');w=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)**1.35*(1+nz*r2.random(len(e)))+1e-3;return e,w
SPEC={'left_anterior_descending_artery':(AV,1.9,.75),'right_coronary_artery':(AV,1.9,1.15),'diagonal_branch_of_left_anterior_descending_artery':(AV,1.6,.85),'diagonal_branch_of_anterior_descending_branch_of_left_coronary_artery':(AV,1.05,.55),'left_marginal_branch':(AV,1.1,.55),'right_marginal_artery':(AV,1.05,.5),'right_posterior_descending_artery':(CR,1.25,.6),
 'great_cardiac_vein':(np.array([23,15,-27.]),1.75,.85),'middle_cardiac_vein':(CR,1.7,.8),'small_cardiac_vein':(CR,1.0,.6),'anterior_cardiac_vein':(np.array([-46,0,20.]),.75,.7)}
SOST={};RAD={};b64=lambda a:base64.b64encode(a.tobytes()).decode()
for k,(o0,R0,R1) in SPEC.items():
    v,f=P[k];v=np.array(v,float);N=VN(v,f);t=T(v);c=np.array([v[j].mean(0) for j in t.query_ball_point(v,2.2)])
    e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);w=np.linalg.norm(c[e[:,0]]-c[e[:,1]],axis=1)+1e-4;G=coo_matrix((np.r_[w,w],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(len(v),)*2).tocsr()
    d=dijkstra(G,indices=np.linalg.norm(v-o0,axis=1).argmin());bad=~np.isfinite(d);d[bad]=np.linalg.norm(v[bad]-o0,axis=1);u=np.clip(d/np.quantile(d,.98),0,1);Rr=R0+(R1-R0)*u**.8
    dd,j=tV.query(c);hh=((c-SV[j])*SN[j]).sum(1);near=dd<5;push=np.where(near,np.clip(Rr*.55-hh,0,2.2),0);nn=SN[j]
    for _ in range(12): # spinta uniforme lungo il vaso
        push=np.array([push[q].mean() for q in t.query_ball_point(v,2.0)])
    c=c+nn*push[:,None];nv=c+N*Rr[:,None];P[k]=(nv,f);RAD[k]=(c,Rr,d);SOST[k]=b64((nv*100).round().astype('<i2'))
bif=np.array([-1.8,33.2,-15.3])
RAMI={}
def liscia(p,s=1.6,passo=1.0):
    p=np.asarray(p,float);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];m=max(5,int(L[-1]/passo));u=np.linspace(0,L[-1],m);q=np.stack([np.interp(u,L,p[:,i]) for i in range(3)],1);a,z=q[0].copy(),q[-1].copy()
    q=nd.gaussian_filter1d(q,s,axis=0,mode='nearest');q[0]=a;q[-1]=z;return q
def poisson(v,d,ok):
    i_=r2.permutation(np.where(ok)[0]);o=[]
    for i in i_:
        if not o or np.linalg.norm(v[o]-v[i],axis=1).min()>d(v[i]): o.append(i)
    return o
def albero(roots,passo,k0,cap,lift,minr,forz=()): # cammini di minimo costo che si riuniscono come rami veri; calibro secondo quanti rami terminali alimenta
    e,w=gra(SV,4.2);nS=len(SV);rp=np.vstack([RAD[k][0] for k in roots]);rk=np.concatenate([[i]*len(RAD[k][0]) for i,k in enumerate(roots)]);rr=np.concatenate([RAD[k][1] for k in roots])
    dr,ir=T(rp).query(SV);near=np.where(dr<4)[0];usato={};cnt=np.zeros(nS);tg=poisson(SV,passo,dr>6);tg=sorted(tg,key=lambda i:-dr[i]);cam=[]
    W=w.copy();inrete=np.zeros(nS,bool);inrete[near]=1;par=-np.ones(nS,int)
    fz=[]
    for ki,fr,z in forz: # rami principali: partenza su un vaso dato (frazione di lunghezza), arrivo su un punto della parete
        cc_,_,dd_=RAD[roots[ki]];a=cc_[np.abs(dd_-fr*np.quantile(dd_,.98)).argmin()];fz.append((tV.query(a)[1],tV.query(z)[1]))
    for s0,i in fz+[(None,i) for i in tg]:
        if inrete[i]: continue
        G=coo_matrix((np.r_[W,W],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(nS,nS)).tocsr();D,pr,_=dijkstra(G,indices=np.where(inrete)[0] if s0 is None else np.array([s0]),return_predecessors=True,min_only=True)
        if not np.isfinite(D[i]): continue
        q=[i]
        while (not inrete[q[-1]] if s0 is None else q[-1]!=s0) and pr[q[-1]]>=0: q.append(pr[q[-1]])
        if len(q)<3: continue
        cam.append(q[::-1]);par[q[:-1]]=q[1:]
        inrete[q]=1
        x=i
        while x>=0: cnt[x]+=1;x=par[x]
    fine={};res=[]
    for q in cam:
        q=np.array(q);r=np.clip(k0*np.maximum(cnt[q],1)**.42,minr,cap);base=SV[q]+SN[q]*(r*.45+lift)[:,None]
        if q[0] in fine: p0=fine[q[0]];g_=fine[('g',q[0])];r0=r[1]
        else: j=ir[q[0]];p0=rp[j];g_=int(rk[j]);r0=min(r[1],rr[j]*.8)
        base[0]=p0;p=liscia(base);t=len(p);r=nd.gaussian_filter1d(np.interp(np.linspace(0,1,t),np.linspace(0,1,len(r)),np.r_[r0,r[1:]]),2,mode='nearest');r=r*np.clip((np.arange(t)[::-1]+2)/8,.35,1)
        jj=T(p).query(base)[1]
        for a,b_ in zip(q[1:],jj[1:]): fine[a]=p[b_];fine[('g',a)]=g_
        res.append((g_,p,r))
    return res
lvv=T(ext('heart_left_ventricle')[0]);sinistro=lambda p:lvv.query(p)[0]<1
A_=['left_anterior_descending_artery','right_coronary_artery','diagonal_branch_of_left_anterior_descending_artery','diagonal_branch_of_anterior_descending_branch_of_left_coronary_artery','left_marginal_branch','right_marginal_artery','right_posterior_descending_artery']
nome=['RLAD','RRCA','RCX','RLAD','RCX','RRCA','RPDA']
FZ=[(3,1,[55,-12,34]),(0,.42,[48,-30,46]),(0,.62,[40,-38,49]),(4,1,[59,-14,14]),(2,.55,[56,-20,-4]),(2,1,[44,-36,2]),(1,.12,[-6,14,26]),(1,.35,[-10,-14,46]),(5,1,[8,-34,50]),(6,.25,[24,-38,-8]),(6,.5,[36,-42,12])]
for g_,p,r in albero(A_,lambda p:8 if sinistro(p) else 11,.29,1.05,.5,.2,FZ): RAMI.setdefault(nome[g_],[]).append((p,r))
Vv=['great_cardiac_vein','middle_cardiac_vein','small_cardiac_vein','anterior_cardiac_vein','coronary_sinus'];c_=np.array(P['coronary_sinus'][0]);t_=T(c_);cc=np.array([c_[j].mean(0) for j in t_.query_ball_point(c_,5)]);RAD['coronary_sinus']=(cc,np.full(len(cc),2.),None)
for g_,p,r in albero(Vv,lambda p:11 if sinistro(p) else 15,.33,1.15,.5,.22): RAMI.setdefault('VLV',[]).append((p,r))
# tronco comune, perforanti settali, arterie del nodo del seno e del nodo AV
lm=np.array([[-7.5,33.6,-11.5],[-5,34.3,-13.2],bif,[1.5,31.5,-15.5]]);RAMI['LM']=[(liscia(lm,1,.8),np.full(max(5,int(np.linalg.norm(np.diff(lm,axis=0),axis=1).sum()/.8)),2.0))]
cl,rl,dl=RAD['left_anterior_descending_artery'];cp_=RAD['right_posterior_descending_artery'][0];sv=np.array(P['interventricular_septum'][0]);ts=T(sv);RAMI['SETT']=[]
D_=np.array([.38803,-.49716,.77606])
for f_ in np.linspace(.14,.8,8):
    a=cl[np.abs(dl-np.quantile(dl,f_)).argmin()];z=cp_[np.abs((cp_-a)@D_).argmin()];dr_=(z-a)/np.linalg.norm(z-a);L=26*(1-.6*f_)+r2.uniform(-3,3);p=[a]
    for s_ in np.linspace(3,L,9): c=a+dr_*s_+D_*s_*.18;p.append(sv[ts.query(c,60)[1]].mean(0)*.75+c*.25)
    p=liscia(p);RAMI['SETT'].append((p,np.linspace(.62-.2*f_,.18,len(p))))
def via(k,pp,r0,r1):
    v,N=ext(k);e,w=gra(v,4.5,.3);G=coo_matrix((np.r_[w,w],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(len(v),)*2).tocsr();from scipy.sparse.csgraph import connected_components as cc_;lb=cc_(G)[1];ok=np.where(lb==lb[T(v).query(pp[-1])[1]])[0];t=T(v[ok]);o=[]
    for a,z in zip(pp,pp[1:]):
        i,j=ok[t.query(a)[1]],ok[t.query(z)[1]];d,pr=dijkstra(G,indices=i,return_predecessors=True);assert np.isfinite(d[j]),(k,a,z);q=[j]
        while q[-1]!=i: q.append(pr[q[-1]])
        o+=q[::-1]
    return v[o]+N[o]*.35
cr,_,dc_=RAD['right_coronary_artery'];a=cr[np.abs(dc_-14).argmin()];p=liscia(np.vstack([a,via('right_cardiac_atrium',[a,[-46,31,-3]],0,0)]));RAMI['SNA']=[(p,np.linspace(.6,.3,len(p)))]
a=RAD['right_posterior_descending_artery'][0][RAD['right_posterior_descending_artery'][2].argmin()];p=liscia([a,(a+CR)/2+[1,2,2],[-14.5,-7,-15],[-16.6,.5,-9.5]]);RAMI['AVNA']=[(p,np.linspace(.55,.28,len(p)))]
print({k:(len(v),round(sum(np.linalg.norm(np.diff(p,axis=0),axis=1).sum() for p,_ in v))) for k,v in RAMI.items()})
gC=grid(np.vstack([pts(k,.5) for k in COR]));W=gA|gV|gS|gC
gR=grid(np.vstack([p for k in RAMI if k not in('SETT','AVNA') for p,r in RAMI[k] if r.max()>.45]))
R=9;big=dist(W|blk)<R;H=dist(flood(big))>R   # chiusura morfologica
dA,dV,dC=dist(gA),dist(gV),dist(gC);dW=np.minimum(dA,dV);dS=dist(gS)
noise=nd.gaussian_filter(rng.standard_normal(n),3.2);noise/=noise.std()
fine=nd.gaussian_filter(rng.standard_normal(n),1.5);fine/=fine.std()
ex=nd.binary_dilation(out,iterations=int(np.ceil(th))+1)
groove=(dC<13+2*noise)|((dA<10)&(dV<10))|((dS<7)&(dV<9)&(X[...,1]<48))
fill=H&ex&groove
layer=ex&(dW<2.6*np.exp(-(dC/8)**2)*(1+.35*noise)+.3)&(dC<16)
fat=fill|layer
# scopre le coronarie: niente grasso sopra il vaso
i=nd.distance_transform_edt(~gC,return_indices=True)[1];dWv=dW[tuple(i)]

dR,i=nd.distance_transform_edt(~gR,return_indices=True);fat&=~((dR<1.3)&(dW>dW[tuple(i)]+.4))
fat&=~blk
f=nd.gaussian_filter(fat.astype(float),1.35)+.03*fine*(nd.gaussian_filter(fat.astype(float),1.5)>.2)
cz=np.maximum(dC-2.6,nd.gaussian_filter(dWv,1.5)-.8-dW);f=np.minimum(f,.42+.3*nd.gaussian_filter(cz,1.3)) # solco liscio attorno ai vasi
l,k=nd.label(f>.42);s=np.bincount(l.ravel());s[0]=0;keep=np.isin(l,np.where(s>300)[0]);f=np.where(keep|(f<=.42),f,0)
v,t,_,_=marching_cubes(f,.42);v=v*h+lo;m=trimesh.Trimesh(v,t);trimesh.smoothing.filter_taubin(m,iterations=12)
v,t=fs.simplify(np.array(m.vertices,np.float32),np.array(m.faces),target_count=26000)
m=trimesh.Trimesh(v,t);m.fix_normals()
if m.volume<0:m.invert()
print('grasso',len(m.vertices),len(m.faces),'mL',m.volume/1000)
b=lambda a:base64.b64encode(a.tobytes()).decode()
open('../dati-moto.js','w').write('// Grasso epicardico schematico, derivato dalla geometria HuBMAP/HRA (CC BY 4.0). Generato da strumenti/moto.py\nCUORE.parti.push('+json.dumps(['epicardial_fat',b((np.array(m.vertices)*100).round().astype('<i2')),b(np.array(m.faces).astype('<u2')),''])+');')
# faccia interna (endocardio) o esterna (epicardio) di ogni vertice delle camere: guarda se poco oltre la superficie si è fuori dal cuore
FL={}
for k in CAM[:4]:
    v,t_=P[k];N=np.array(trimesh.Trimesh(v,t_,process=False).vertex_normals);q=np.zeros(len(v))
    for d in (3,4.5,6):
        i=np.clip(np.round((v+N*d-lo)/h).astype(int),0,n-1);q+=out[tuple(i.T)]
    G=trimesh.Trimesh(v,t_,process=False).edges_unique;x=1-q/3
    for _ in range(12):
        s=x.copy();c=np.ones(len(v));np.add.at(s,G[:,0],x[G[:,1]]);np.add.at(s,G[:,1],x[G[:,0]]);np.add.at(c,G[:,0],1);np.add.at(c,G[:,1],1);x=s/c
    FL[k]=b((x*255).round().astype(np.uint8));print(k,'interno %.2f'%(x>.5).mean())
# cavità: serve a distinguere l'endocardio dalle facce di contatto fra pareti
dP=dist(gA|gV|gS);cav=np.zeros(n,bool);l_,_=nd.label((dP>1.0)&~nd.binary_dilation(out,iterations=3)&~nd.binary_dilation(blk,iterations=2))
for p in CV: cav|=l_==l_[tuple(np.round((np.array(p)-lo)/h).astype(int))]
assert cav.sum()*h**3<3e5,'cavità aperte verso l\'esterno'
cvs=nd.gaussian_filter((dist(cav)<2.6).astype(float),1.6);lms=nd.gaussian_filter((dist(blk)<3.5).astype(float),1.6);EN={} # campi lisci: il bordo degli strati non segue i triangoli
def liscia_mesh(x,v,f,m):
    e=trimesh.Trimesh(v,f,process=False).edges_unique;w=1/(np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)+.3);k_=.4
    for _ in range(m):
        s=np.zeros(len(v));c=np.full(len(v),1e-9);np.add.at(s,e[:,0],x[e[:,1]]*w);np.add.at(s,e[:,1],x[e[:,0]]*w);np.add.at(c,e[:,0],w);np.add.at(c,e[:,1],w);x=x*(1-k_)+k_*s/c
    return x
for k in CAM:
    v,t_=P[k];N=np.array(trimesh.Trimesh(v,t_,process=False).vertex_normals);x=nd.map_coordinates(cvs,((v+N*1.6-lo)/h).T,order=1,mode='nearest')
    if k in FL: x=np.maximum(x,(nd.map_coordinates(lms,((v+N*1.6-lo)/h).T,order=1)*(np.frombuffer(base64.b64decode(FL[k]),np.uint8)/255)))
    x=liscia_mesh(x,v,t_,14);x=np.clip((x-.5)*2.2+.5,0,1);EN[k]=b((x*255).round().astype(np.uint8));print(k,'endocardio %.2f'%(x>.5).mean())
print('cavità mL',cav.sum()/1000)
VE={}
for k in CAM[:4]:
    v=P[k][0];i=tuple(np.clip(np.round((v-lo)/h).astype(int),0,n-1).T);a=np.exp(-(np.maximum(dC[i]-2,0)/8.5)**2);g_=np.exp(-(np.maximum(np.maximum(dA[i],dV[i])-3,0)/8)**2);r_=np.exp(-(dR[i]/3.5)**2)*.62;VE[k]=b((np.maximum(np.maximum(a,g_),r_)*255).round().astype(np.uint8))
Rn=lambda a,q=2:np.round(np.asarray(a),q).ravel().tolist()
open('../dati-moto.js','a').write('\nCUORE.interno='+json.dumps(FL)+';\nCUORE.cavo='+json.dumps(EN)+';\nCUORE.velo='+json.dumps(VE)+';\nCUORE.sost='+json.dumps(SOST)+';\nCUORE.rami='+json.dumps({k:[[Rn(p),Rn(r)] for p,r in v] for k,v in RAMI.items()},separators=(',',':'))+';')
# lembi: per ogni vertice lo spostamento verso la posizione chiusa (dC) e aperta (dO); l'anulus resta fermo
aa=P['ascending_aorta'][0].mean(0)-P['aortic_valve'][0].mean(0);LM={}
for k,ax,tre in [('mitral_valve',[.47,-.39,.79],0),('tricuspid_valve',[.77,-.12,.63],1),('aortic_valve',aa,2),('pulmonary_valve',[-.22,.6,-.75],2)]:
    v=P[k][0];a=np.array(ax,float);a/=np.linalg.norm(a);u=np.cross(a,[0,0,1]);u/=np.linalg.norm(u);e=np.cross(a,u);M=np.stack([u,e,a],1);c=v.mean(0);q=(v-c)@M
    B=72
    for _ in range(12): # centra sull'orifizio
        th=np.arctan2(q[:,1],q[:,0]);r=np.hypot(q[:,0],q[:,1]);b_=((th+np.pi)/(2*np.pi)*B).astype(int)%B
        ed=np.array([np.where(b_==j)[0][r[b_==j].argmin()] if (b_==j).any() else -1 for j in range(B)]);ok=ed>=0
        s=q[ed[ok]][:,:2].mean(0);c=c+M[:,:2]@s*.6;q=(v-c)@M
    th=np.arctan2(q[:,1],q[:,0]);r=np.hypot(q[:,0],q[:,1]);A=(np.arange(B)+.5)/B*2*np.pi-np.pi
    fill=lambda x:nd.gaussian_filter1d(np.interp(np.arange(B),np.where(ok)[0],x[ok],period=B),1.0,mode='wrap')
    re=fill(r[ed]);he=fill(q[ed,2]);b_=((th+np.pi)/(2*np.pi)*B).astype(int)%B
    ra=fill(np.array([np.quantile(r[b_==j],.97) if (b_==j).any() else 0 for j in range(B)]))
    E=np.stack([re*np.cos(A),re*np.sin(A),he],1);n3=np.exp(-3j*A)@nd.gaussian_filter1d(re,2,mode='wrap')
    if tre==0:
        w=np.linalg.svd(E[:,:2])[2][0];C=np.outer(E[:,:2]@w,w)*.96;C=np.c_[C,he*.4+he.max()*.25-3]
    else:
        ph=-np.angle(n3)/3;cm=ph+np.arange(3)*2*np.pi/3;f3=((A-ph)/(2*np.pi/3))%1;i0=np.floor(((A-ph)/(2*np.pi/3))%3).astype(int)
        rc=np.interp(cm,A,re,period=2*np.pi);l=np.where(f3<.5,i0,(i0+1)%3);R_=rc[l]*abs(2*f3-1);C=np.stack([R_*np.cos(cm[l]),R_*np.sin(cm[l]),he*(.5 if tre==1 else 1)-(2 if tre==1 else 1.5)*(1-abs(2*f3-1))],1)
    ro=np.maximum(re,ra*(.8 if tre<2 else .86));OP=np.stack([ro*np.cos(A),ro*np.sin(A),he+(6 if tre<2 else 1)],1)
    it=lambda Y:np.stack([np.interp(th,A,Y[:,i],period=2*np.pi) for i in range(3)],1)
    w=np.clip((it(np.c_[ra,ra,ra])[:,0]-r)/np.maximum(it(np.c_[ra,ra,ra])[:,0]-it(np.c_[re,re,re])[:,0],2),0,1)**(1. if tre<2 else 1.4)
    if tre==2: w*=np.clip((q[:,2]-q[:,2].min())/5,0,1)
    dC,dO=[(w[:,None]*it(Y-E))@M.T for Y in (C,OP)]
    LM[k]=[b((x*100).round().astype('<i2')) for x in (dC,dO)];print(k,'apertura raggio medio %.1f, chiuso %.1f mm'%(re.mean(),np.linalg.norm(C[:,:2],axis=1).mean()),np.abs(dC).max().round(1),np.abs(dO).max().round(1))
open('../dati-moto.js','a').write('\nCUORE.lembi='+json.dumps(LM)+';')
