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
fat&=~((dC<2.4)&(dW>dWv-.3))
fat&=~blk
f=nd.gaussian_filter(fat.astype(float),1.0)+.05*fine*(nd.gaussian_filter(fat.astype(float),1.5)>.2)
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
    for _ in range(4):
        s=x.copy();c=np.ones(len(v));np.add.at(s,G[:,0],x[G[:,1]]);np.add.at(s,G[:,1],x[G[:,0]]);np.add.at(c,G[:,0],1);np.add.at(c,G[:,1],1);x=s/c
    FL[k]=b((x*255).round().astype(np.uint8));print(k,'interno %.2f'%(x>.5).mean())
open('../dati-moto.js','a').write('\nCUORE.interno='+json.dumps(FL)+';')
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
