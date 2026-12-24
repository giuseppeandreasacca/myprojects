import pickle,numpy as np,json,base64
from scipy.spatial import cKDTree as T
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import gaussian_filter1d
import trimesh
rng=np.random.default_rng(7)
P=pickle.load(open('partsm.pkl','rb'))
A=lambda *x:np.array(x,float)
def nrm(v,f): return np.array(trimesh.Trimesh(v,f,process=False).vertex_normals)
N={k:nrm(*P[k]) for k in P}
def graph(v,f,keep=None,noise=0,link=0):
    e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    if link: e=np.vstack([e,T(v).query_pairs(link,output_type='ndarray')])
    e=np.unique(np.sort(e,1),axis=0)
    if keep is not None: e=e[keep[e[:,0]]&keep[e[:,1]]]
    w=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)+1e-3
    if noise: w=w*(1+noise*rng.random(len(w)))
    return coo_matrix((np.r_[w,w],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(len(v),)*2).tocsr()
def smooth(p,s=2,n=None):
    p=np.array(p); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    n=n or max(4,int(L[-1]/1.5)); u=np.linspace(0,L[-1],n)
    q=np.stack([np.interp(u,L,p[:,i]) for i in range(3)],1)
    if n>5:
        a,b=q[0].copy(),q[-1].copy(); q=gaussian_filter1d(q,s,axis=0,mode='nearest'); q[0]=a;q[-1]=b
    return q
class Surf:
    def __init__(s,v,f,keep=None,noise=0,link=0):
        s.v=v;s.keep=np.ones(len(v),bool) if keep is None else keep;s.G=graph(v,f,s.keep,noise,link);s.idx=np.where(s.keep)[0]
        from scipy.sparse.csgraph import connected_components as cc
        _,l=cc(s.G); big=np.bincount(l[s.idx]).argmax(); s.idx=s.idx[l[s.idx]==big]; s.t=T(v[s.idx])
    def near(s,p): return s.idx[s.t.query(p)[1]]
    def path(s,*pts,sm=2,off=0,n=None):
        ids=[s.near(p) for p in pts]; o=[]
        for a,b in zip(ids,ids[1:]):
            d,pr=dijkstra(s.G,indices=a,return_predecessors=True); q=[b]
            while q[-1]!=a: q.append(pr[q[-1]])
            o+=q[::-1]
        return smooth(s.v[o]+(n[o]*off if off else 0),sm)
ra=P['right_cardiac_atrium'];la=P['left_cardiac_atrium'];lv=P['heart_left_ventricle'];rv=P['heart_right_ventricle'];sp=P['interventricular_septum']
RA=Surf(*ra);LA=Surf(*la)
cRA=A(-37,3,-3); inRA=((cRA-ra[0])*N['right_cardiac_atrium']).sum(1)>0; RAi=Surf(*ra,keep=inRA,link=3)
cLA=A(-12,24,-32); outLA=((la[0]-cLA)*N['left_cardiac_atrium']).sum(1)>0; LAo=Surf(*la,keep=outLA,link=3); LAi=Surf(*la,keep=~outLA,link=3)
outRA=((ra[0]-cRA)*N['right_cardiac_atrium']).sum(1)>0; RAo=Surf(*ra,keep=outRA,link=3)
# --- anchors
CSos=A(-17.1,-15.3,-22.3);TVs=A(-14.2,-11.6,-9);apexK=A(-15.9,6,-5)
SAh=RAo.v[RAo.near([-46,31,-3])];SAt=RAo.v[RAo.near([-53,23.5,-2])]
ms=A(-13,8.5,-5)
AVN=A(-17.2,1.5,-9)
# septum sides: RV side vs LV side
sv,sf=sp;ax=A(-.62,-.1,.78);ax/=np.linalg.norm(ax);side=N['interventricular_septum']@ax
SR=Surf(sv,sf,keep=side>.0,link=3);SL=Surf(sv,sf,keep=side<.0,link=3)
crest=SL.v[SL.near([-9,8,-3])];crestR=SR.v[SR.near([-9,7,-1])];print('crest',crest,crestR)
# LV endocardium
base=A(3,3,-22);apex=A(35,-38,42)
def axp(p):
    d=apex-base;t=np.clip(((p-base)@d)/(d@d),0,.92);return base+t[:,None]*d
cen=axp(lv[0])+0
inLV=((cen-lv[0])*N['heart_left_ventricle']).sum(1)>0
nS,nL=len(sv),len(lv[0]); EV=np.vstack([sv,lv[0]]);EF=np.vstack([sf,lv[1]+nS]);kp=np.r_[side<0,inLV]
EL=Surf(EV,EF,kp,noise=1.5,link=4)
rvn=N['heart_right_ventricle'];ts=T(sv);q=sv[ts.query(rv[0])[1]];inRV=((q-rv[0])*rvn).sum(1)>0
RVV=np.vstack([sv,rv[0]]);ER=Surf(RVV,np.vstack([sf,rv[1]+nS]),np.r_[side>0,inRV],noise=1.5,link=4)
palV,pmV,paR=P['papillary_muscle_of_heart_anterolateral'][0],P['papillary_muscle_of_heart_posteromedial'][0],P['papillary_muscle_of_heart_anterior'][0]
d=(apex-base)/np.linalg.norm(apex-base)
AB=((EL.v[EL.idx]-base)@d)/np.linalg.norm(apex-base)
FW=EL.idx[EL.idx>=nS];tF=T(EL.v[FW])
print('AB',AB.min(),AB.max(),len(FW))
def pbase(v,sgn): # inserzione sulla parete libera: proietta il papillare verso l'esterno (alto = AL, basso = PM)
    c=v.mean(0);ax=base+((c-base)@d)*d;o=c-ax;o=o/np.linalg.norm(o)+A(0,sgn*.6,0);return EL.v[FW[tF.query(c+o*9+d*6)[1]]]
pal,pm=pbase(palV,1),pbase(pmV,-1);print('pap',pal,pm)
C=[] # conduction: id,r,points,t0,t1
def add(id,pts,r,v=None,t0=None,t1=None,grp=None):
    pts=np.array(pts);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    t=t0+(L/v if v else L/L[-1]*(t1-t0)); C.append(dict(id=id,r=r,p=pts,t=t)); return t[-1]
sa=RAo.path(SAh,(SAh+SAt)/2,SAt,off=.6,n=N['right_cardiac_atrium']); add('SAN',sa,2.0,t0=0,t1=4)
print('SAN len',np.linalg.norm(np.diff(sa,axis=0),axis=1).sum())
# --- atrial activation
CV=1.0
sid=[RAo.near(p) for p in sa]
GA=graph(*ra,link=3); dRA=dijkstra(GA,indices=sid,min_only=True); tRA=dRA/CV; tRA[~np.isfinite(tRA)]=np.nan
bbR=RAo.v[RAo.near([-36,33,-20])]; bbMid=LAo.v[LAo.near([-24,33,-24])]
# Bachmann: from SVC-RA junction, anterior LA wall under the roof, to LAA base
bb=np.vstack([[SAh+A(1,1,0),(SAh+bbR)/2+A(0,2,1.5),(bbR+bbMid)/2+A(0,1.5,1)],LAo.path(bbMid,[-11,39,-23],[-2,41,-21],off=1,n=N['left_cardiac_atrium'])]);bb=smooth(bb,3)
tb=add('BB',bb,1.3,v=1.3,t0=6)
bbi=int(np.linalg.norm(bb-bbMid,axis=1).argmin()); tbm=C[-1]['t'][bbi]; print('BB LA entry ms',tbm,'end',tb)
GL=graph(*la,link=3)
src=[LAo.near(p) for p in bb[bbi:]]; st=C[-1]['t'][bbi:]
dL=np.min([dijkstra(GL,indices=s)/CV+t for s,t in zip(src,st)],0)
iCS=RA.near(CSos); tcs=tRA[iCS]; dc=dijkstra(GL,indices=LA.near(CSos))/CV+tcs+3; tLA=np.minimum(dL,dc)
print('RA max',np.nanmax(tRA),'LA max',tLA.max(),'CSos t',tcs)
tA=tRA[RA.near(AVN)]; print('A at AVN',tA)
# internodal (preferential routes, not insulated tracts)
fo=A(-24,9,-22)
r1=RAi.path(SAh,[-30,26,-5],apexK,off=-0.3,n=N['right_cardiac_atrium']); add('INT',r1,.6,t0=2,t1=tA)
r2=RAi.path(SAh,[-45.8,29.4,-4.8],[-30,22,-24],[-23.5,-2,-22],AVN); add('INT',r2,.6,t0=2,t1=tA)
ct=[A(-45.8,29.4,-4.8),A(-55.7,18.3,-1.5),A(-60.4,6.4,-.5),A(-59.8,-3.4,10.4),A(-57.9,-15.3,11.1),A(-52.2,-26.3,8.3),A(-43.7,-33.7,1.3)]
CT=RAi.path(*ct,sm=3); r3=RAi.path(*ct[:6],[-30,-24,-18],CSos+A(0,-3,2),AVN); add('INT',r3,.6,t0=2,t1=tA)
# --- AV node / His
AH,HV=80,42; tH=tA+AH; tV=tH+HV
add('AVN',smooth([AVN+A(-.4,-2.6,-2.2),AVN,AVN+A(.8,2,1.6)],1,8),1.9,t0=tA,t1=tH-6)
add('NEI',smooth([AVN+A(-.4,-2.2,-2),A(-15.6,-6,-13),A(-15.2,-11,-16.5)],1.5,12),.8,t0=tA-4,t1=tA+4)
His=smooth([AVN+A(.8,2,1.6),ms+A(-1.2,-1.6,-.6),ms,(crest+crestR)/2+A(0,1,0)],1.2,14); add('HIS',His,1.0,t0=tH-6,t1=tH+6)
# bundle branches
SA=SL.v[SL.near([12,-2,6])]  # LV septal mid
lbb=SL.path(crest,SL.v[SL.near(crest+ (SA-crest)*.55)],sm=2,off=.5,n=N['interventricular_septum']); lbb=np.vstack([His[-1:],lbb]); add('LBB',lbb,1.0,t0=tH+6,t1=tH+18); e=lbb[-1]
mk=lambda *p,**k:EL.path(*p,sm=3)
sepT=EL.v[EL.near([15,-14,14])]
lsf=mk(e,sepT);laf=mk(e,pal);lpf=mk(e,pm)
add('LSF',lsf,.7,t0=tH+18,t1=tV);add('LAF',laf,.75,t0=tH+18,t1=tV+3);add('LPF',lpf,.85,t0=tH+18,t1=tV+5)
print('fasc ends',sepT,pal,pm)
pb=ER.v[ER.near(paR[paR[:,2]>40].mean(0) if (paR[:,2]>40).any() else paR.mean(0))]
sm_=SR.v[SR.near([12,-18,28])]
rbb=SR.path(crestR,[2,-6,14],sm_,sm=3,off=.5,n=N['interventricular_septum']); rbb=np.vstack([His[-1:],rbb]); add('RBB',rbb,.8,t0=tH+6,t1=tV)
mb=smooth([rbb[-1],(rbb[-1]+pb)/2+A(0,-1.5,-1),pb],1.5,14); add('MB',mb,.9,t0=tV,t1=tV+10)
# --- Purkinje trees
def tree(S,ends,ntgt,lim,tag,r,v=2.6):
    ids=[S.near(p) for p,_ in ends];D=dijkstra(S.G,indices=ids,return_predecessors=True);d_,pr=D
    dd=d_+np.array([[t*v] for _,t in ends]);own=dd.argmin(0); cand=S.idx[(np.isfinite(dd.min(0)[S.idx]))&lim(S.v[S.idx])]
    # farthest-point-like sampling
    pick=[];o=rng.permutation(cand);pp=np.empty((0,3))
    for i in o:
        if len(pp)==0 or np.linalg.norm(pp-S.v[i],axis=1).min()>ntgt: pick.append(i);pp=np.vstack([pp,S.v[i]])
    used=set()
    for i in pick:
        k=own[i];q=[i]
        while q[-1]!=ids[k] and q[-1] not in used: q.append(pr[k][q[-1]])
        used|=set(q)
        if len(q)>1:
            q=q[::-1];pts=smooth(S.v[q],1.2,max(3,int(d_[k][i]-d_[k][q[0]])//4+2));add(tag,pts,r,t0=ends[k][1]+d_[k][q[0]]/v/1.4,t1=ends[k][1]+d_[k][i]/v/1.4)
    return dd.min(0)/v/1.4,pick
ab=lambda p:((p-base)@d)/np.linalg.norm(apex-base)
tEL,k1=tree(EL,[(sepT,tV),(pal,tV+3),(pm,tV+5)],7.5,lambda p:(ab(p)>.3)&(ab(p)<1.15),'PKJ',.32)
tER,k2=tree(ER,[(rbb[-1],tV),(pb,tV+10)],9,lambda p:(p[:,1]<8),'PKJ',.32)
print('purkinje rami',len(k1),len(k2))
# --- ventricular activation: endocardium via Purkinje, then transmural ~0.45 m/s
endoV=np.vstack([EL.v[EL.idx],ER.v[ER.idx]]);
def clean(G,ids,v,fast): return None
ELg=graph(EV,EF,kp,link=4);ERg=graph(RVV,np.vstack([sf,rv[1]+nS]),np.r_[side>0,inRV],link=4)
def endo(G,ends,v): return np.min([dijkstra(G,indices=i)/v+t for i,t in ends],0)
tl=endo(ELg,[(EL.near(sepT),tV),(EL.near(pal),tV+3),(EL.near(pm),tV+5)],2.0)
tr=endo(ERg,[(ER.near(rbb[-1]),tV+3),(ER.near(pb),tV+10)],2.0)
et=np.r_[tl[EL.idx],tr[ER.idx]];ok=np.isfinite(et);et=et[ok];endoV=endoV[ok];ek=T(endoV)
def vent(v):
    dd,ii=ek.query(v,k=60); return (et[ii]+dd/.5).min(1)
def sm(t,v,f,n=6):
    G=graph(v,f);G.data[:]=1;G=G+__import__('scipy').sparse.identity(len(v));s=np.asarray(G.sum(1)).ravel()
    for _ in range(n): t=G@t/s
    return t
TT={'right_cardiac_atrium':sm(np.nan_to_num(tRA,nan=60),*ra),'left_cardiac_atrium':sm(tLA,*la)}
for k in P:
    if 'ventric' in k or 'papillary' in k: TT[k]=sm(vent(P[k][0]),*P[k])
print({k:(t.min().round(),t.max().round()) for k,t in TT.items()},'tH',tH,'tV',tV)
# --- EP landmarks
M={}
TVinf=A(-30.9,-32.8,5.2)
iv=P['inferior_vena_cava_a'][0];dr,_=T(iv).query(ra[0]);rim=ra[0][(dr<2.5)&inRA];print('rim',len(rim),rim.mean(0))
ivA=rim[np.linalg.norm(rim-TVinf,axis=1).argmin()]
M['CTI']=[RAi.path(TVinf,ivA,sm=1.5)];M['CT']=[CT]
M['EV']=[RAi.path(ivA+A(-12,4,4),ivA,[-27,-21.4,-26.1],sm=2)]
M['KOCH']=[RAi.path(apexK,TVs,CSos,sm=1.5),RAi.path(CSos,[-21,-5,-19],apexK,sm=2)]
def ring(c,n,r,S=None,k=40):
    n=n/np.linalg.norm(n);u=np.cross(n,[0,1,.1]);u/=np.linalg.norm(u);w=np.cross(n,u);a=np.linspace(0,2*np.pi,k+1)
    p=c+r*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w)
    if S is not None: p=S.v[S.idx][S.t.query(p)[1]]; p=np.vstack([p[:-1]]*3);p=gaussian_filter1d(p,2,axis=0)[k:2*k+1]
    return p
M['FO']=[ring(A(-24,8,-22),A(-.9,.0,.4),7.5,RAi)];M['CSO']=[ring(CSos,A(-.8,.1,-.3),4.5)]
def ostium(q):
    v=P['pulmonary_vein_'+q][0];dd,_=T(la[0]).query(v);w=v[dd<2];c=w.mean(0);n=np.linalg.svd(w-c)[2][2];return ring(c,n,np.linalg.norm(w-c,axis=1).mean()+1)
M['PVL']=[ostium('L_sup'),ostium('L_inf')];M['PVR']=[ostium('R_sup'),ostium('R_inf')]
M['RIDGE']=[LAo.path([16.7,46,-22],[15.8,37.5,-31],[17,28,-38],sm=2,off=.5,n=N['left_cardiac_atrium'])]
CSl=A(23,15.3,-27.4)
M['MI']=[LAi.path([14,17,-44],[14,18,-34],[17,14,-26],sm=1.5)]
M['VOM']=[LAo.path(CSl,[17,24,-33],[15.8,37.5,-31],[13,45,-27],sm=2,off=1.2,n=N['left_cardiac_atrium'])]
M['ROOF']=[LAo.path(ostium('L_sup').mean(0)+A(-6,0,0),[-15,40,-38],ostium('R_sup').mean(0)+A(5,3,0),sm=3,off=.6,n=N['left_cardiac_atrium'])]
av=P['aortic_valve'][0];ac=(av.min(0)+av.max(0))/2;axA=np.linalg.svd(av-av.mean(0))[2]
aa=P['ascending_aorta'][0];up=aa.mean(0)-ac;up/=np.linalg.norm(up)
f=lambda p:(p-ac)-((p-ac)@up)*up
u=f(A(-15.9,24.1,.7));u/=np.linalg.norm(u);l=f(A(-6.7,34.4,-12.1));l/=np.linalg.norm(l);nn=-(u+l);nn/=np.linalg.norm(nn);c0=ac-up*4
cup=lambda n:ring(c0+n*5.5,up,4.4)
M['RCC'],M['LCC'],M['NCC']=[cup(u)],[cup(l)],[cup(nn)]; print('cuspidi ang',np.degrees(np.arccos(u@l)),'NCC',c0+nn*6)
M['MS']=[ring(ms,A(-.7,.1,.6),3)]
M['AMC']=[smooth([c0+(nn+l)/np.linalg.norm(nn+l)*9-up*3+w*A(6,6,0) for w in(-1,0,1)],1,6)]
pv=P['pulmonary_valve'][0].mean(0);M['RVOT']=[ring(pv+A(-1,-11,4),A(0,1,-.15),11.5)]
lvo=Surf(*lv,keep=~inLV);lad=P['left_anterior_descending_artery'][0];cx=P['diagonal_branch_of_left_anterior_descending_artery'][0];bif=A(-1.8,33.2,-15.3)
a1=lad[(np.linalg.norm(lad-bif,axis=1)-26).__abs__().argmin()];a2=cx[(np.linalg.norm(cx-bif,axis=1)-24).__abs__().argmin()]
from scipy.interpolate import splprep,splev
cS=A(16,-6,8);oS=lambda p,k:p+(p-cS)/np.linalg.norm(p-cS)*k
q=np.array([oS(bif,1),oS((bif+a1)/2,3),oS(a1,1),oS((a1+a2)/2,5),oS(a2,1),oS((bif+a2)/2,3),oS(bif,1)]);M['SUM']=[np.array(splev(np.linspace(0,1,48),splprep(q.T,s=0,per=1)[0])).T];print('summit',bif,a1,a2)
# neighbours (schematic)
al=np.vstack([la[0]]);eso=[]
for y in np.linspace(75,-45,30):
    w=al[(abs(al[:,1]-np.clip(y,-6,48))<5)&(abs(al[:,0]+20)<8)];eso.append([-21+.04*y,y,(w[:,2].min() if len(w) else -45)-6.5])
M['ESO']=[smooth(gaussian_filter1d(np.array(eso),3,axis=0),2,40)]
sv_=P['superior_vena_cava'][0];hull=np.vstack([sv_,ra[0],iv]);pr_=[]
for y in np.linspace(80,-50,34):
    z=-14+.02*(y-20);w=hull[(abs(hull[:,1]-y)<5)&(abs(hull[:,2]-z)<7)];pr_.append([w[:,0].min()-1.8 if len(w) else -58,y,z])
pr_=np.array(pr_);pr_[:,0]=gaussian_filter1d(pr_[:,0],1.5)-.6;M['PHR']=[smooth(pr_,1.5,50)]
hl=np.vstack([la[0],lv[0],P['pulmonary_trunk'][0],P['pulmonary_vein_L_sup'][0]]);pl=[]
for y in np.linspace(80,-38,34):
    z=np.interp(y,[-38,0,40,80],[22,8,-9,-14]);w=hl[(abs(hl[:,1]-y)<6)&(abs(hl[:,2]-z)<7)];pl.append([w[:,0].max()+2.4 if len(w) else 20,y,z])
pl=np.array(pl);pl[:,0]=np.maximum(gaussian_filter1d(pl[:,0],2),pl[:,0]*0+gaussian_filter1d(pl[:,0],2))+1;M['PHL']=[smooth(pl,1.5,50)]
Ln=lambda p:float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum())
print('CTI mm',Ln(M['CTI'][0]),'MI mm',Ln(M['MI'][0]),'HIS-CSos',np.linalg.norm(ms-CSos))
# --- output
b64=lambda a:base64.b64encode(a.tobytes()).decode()
def part(k):
    v,f=P[k];t=TT.get(k);assert len(v)<65536
    return [k,b64((v*100).round().astype('<i2')),b64(f.astype('<u2')),b64(np.clip(t*4,0,65535).round().astype('<u2')) if t is not None else '']
O='../';hk=[k for k in P if k in TT or 'valve' in k];
hdr='// Geometria: HuBMAP/HRA 3D Reference Organ (Visible Human Male, NLM), CC BY 4.0. Generato da strumenti/build.py\n'
for n,ks in [('dati-camere.js',hk),('dati-vasi.js',[k for k in P if k not in hk])]:
    open(O+n,'w').write(hdr+'\n'.join('CUORE.parti.push('+json.dumps(part(k))+');' for k in ks))
R=lambda a,n=2:np.round(a,n).ravel().tolist()
open(O+'dati-conduzione.js','w').write(hdr+'CUORE.conduzione='+json.dumps([[c['id'],c['r'],R(c['p']),R(c['t'],1)] for c in C],separators=(',',':'))+';\nCUORE.reperi='+json.dumps({k:[R(p) for p in v] for k,v in M.items()},separators=(',',':'))+';\nCUORE.tempi='+json.dumps(dict(A=float(tA),H=float(tH),V=float(tV),fine=float(max(TT['heart_left_ventricle'].max(),TT['heart_right_ventricle'].max())),atri=float(max(TT['left_cardiac_atrium'].max(),TT['right_cardiac_atrium'].max())),
 CS=[float(tLA[LA.near(p)]) for p in P['coronary_sinus'][0][[np.argmin(np.linalg.norm(P['coronary_sinus'][0]-q,axis=1)) for q in (CSos,A(-5,-14,-38),A(12,-3,-40),CSl)]]],HRA=float(tRA[RA.near([-50,31,-12])]),RVA=float(TT['heart_right_ventricle'][np.argmin(np.linalg.norm(rv[0]-A(30,-40,42),axis=1))]))) +';')
