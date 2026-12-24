# Reperi elettrofisiologici come superfici appoggiate all'endocardio (forma e rilievo ricostruiti). Da eseguire dopo build.py
import re,json,numpy as np,base64
src=open('build.py').read();exec(src[:src.index('C=[] # conduction')])
J=open('../dati-conduzione.js').read();L={k:[np.array(p).reshape(-1,3) for p in v] for k,v in json.loads(re.search(r'CUORE\.reperi=(\{.*?\});\n',J).group(1)).items()}
from scipy.ndimage import gaussian_filter
un=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9);ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
class Sup: # superficie campionata fitta: proiezione liscia e normale verso la cavità
    def __init__(s,parts):
        Q=[];M_=[]
        for k,keep in parts:
            v,f=P[k];f=f[keep[f].all(1)];m=trimesh.Trimesh(v,f,process=False);p,i=trimesh.sample.sample_surface(m,int(m.area*5),seed=1);Q.append(p);M_.append(m.face_normals[i])
        s.p=np.vstack(Q);s.n=np.vstack(M_);s.t=T(s.p)
    def __call__(s,q,k=14):
        sh=q.shape;q=q.reshape(-1,3);d,i=s.t.query(q,k=k);w=np.exp(-(d-d[:,:1])**2/3)[...,None];w/=w.sum(1,keepdims=True);n=un((s.n[i]*w).sum(1));p=(s.p[i]*w).sum(1);return p.reshape(sh),n.reshape(sh)
SRA=Sup([('right_cardiac_atrium',inRA)]);SLA=Sup([('left_cardiac_atrium',~outLA)]);SRV=Sup([('heart_right_ventricle',inRV),('interventricular_septum',side>0)])
F={};b64=lambda a:base64.b64encode(a.tobytes()).decode()
def met(id,kind,p,a,wrap=False,c=0): # griglia (nu,nv,3) -> triangoli
    nu,nv=p.shape[:2];I=np.arange(nu*nv).reshape(nu,nv);
    if wrap: I=np.hstack([I,I[:,:1]])
    q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4);f=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]])
    F.setdefault(id,[]).append([kind,b64((p.reshape(-1,3)*100).round().astype('<i2')),b64(f.astype('<u2')),b64((np.clip(a,0,1).reshape(-1)*255).round().astype(np.uint8)),c])
def lin(id,p,r,c=0): F.setdefault(id,[]).append(['l',np.round(p,2).ravel().tolist(),r,c])
def res(p,step=1.,n=None): return smooth(p,1.2,n or max(6,int(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()/step)))
def gl(p,s=(1,1),wrap=False): return np.stack([gaussian_filter(p[...,i],s,mode=['nearest','wrap' if wrap else 'nearest']) for i in range(3)],-1)
def strip(S,path,W,nw=11): # nastro proiettato: griglia, normali, coordinate u (0-1) e s (-1..1)
    c=res(path);c,n=S(c);c=gaussian_filter1d(c,1.5,axis=0);t=un(np.gradient(c,axis=0));b=un(np.cross(n,t));s=np.linspace(-1,1,nw);u=np.linspace(0,1,len(c));w=np.broadcast_to(np.asarray(W if np.ndim(W) else [W]*len(c)),len(c))
    g=c[:,None]+b[:,None]*(s[None,:]*w[:,None]/2)[...,None];g,n=S(g);return gl(g),un(gl(n)),np.broadcast_to(u[:,None],g.shape[:2]),np.broadcast_to(s,g.shape[:2])
def rilievo(id,S,path,W,H,nw=11,ends=.08): # rilievo muscolare che nasce dalla parete
    g,n,u,s=strip(S,path,W,nw);e=ss(0,ends,u)*ss(0,ends,1-u);h=.3+H*np.cos(s*np.pi/2)**1.3*e;met(id,'t',g+n*h[...,None],np.ones(g.shape[:2]));return g+n*h[...,None]
Z=.95
def zona(id,S,g,c=0,bordo=True,wrap=False,sm=1):
    if S is not None: g,n=S(g);g=gl(g,(sm,sm),wrap);n=un(gl(n,(2,2),wrap));g=g+n*Z
    met(id,'z',g,np.ones(g.shape[:2]),wrap,c)
    if bordo:
        if wrap: [lin(id,np.vstack([r,r[:1]]),.3,c) for r in (g[0],g[-1])]
        else: lin(id,np.vstack([g[:,0],g[-1,1:],g[::-1,-1][1:],g[0,::-1][1:]]),.3,c)
    return g
def ruled(p,q,nu,nv): p=res(p,n=nu);q=res(q,n=nu);v=np.linspace(0,1,nv)[None,:,None];return p[:,None]*(1-v)+q[:,None]*v
def polare(c,n,r0,r1,nr=9,na=48):
    n=un(n);u=un(np.cross(n,[0,1,.1]));w=np.cross(n,u);a=np.linspace(0,2*np.pi,na,endpoint=False);r=np.linspace(r0,r1,nr);return c+r[:,None,None]*(np.cos(a)[None,:,None]*u+np.sin(a)[None,:,None]*w)
# --- atrio destro
tv=P['tricuspid_valve'][0];vR=ra[0][inRA];d,_=T(tv).query(vR);an=vR[d<2.5];ct=an.mean(0);nT=np.linalg.svd(an-ct)[2][2];nT=nT if nT@(A(-37,3,-3)-ct)>0 else -nT
yU=un(A(0,1,0)-nT*nT[1]);xU=np.cross(yU,nT);ang=np.arctan2((an-ct)@xU,(an-ct)@yU);print('anulus tricuspidale r',np.linalg.norm(an-ct,axis=1).mean(),'c',ct,'asse',nT)
def TV_(a): # punto dell'anulus all'angolo a (0 alto; segno verso xU)
    dA=np.abs((ang-a+np.pi)%(2*np.pi)-np.pi);w=np.exp(-(dA/.12)**2);return (an*w[:,None]).sum(0)/w.sum()
aa_=lambda p:np.arctan2((p-ct)@xU,(p-ct)@yU)
CTp=L['CT'][0];g=rilievo('CT',SRA,CTp,8,3.4)
cc=res(CTp);sett=aa_(TVs:=A(-14.2,-11.6,-9));inf=aa_(A(-32,-33.8,4.4));print('ang settale %.2f inf %.2f'%(sett,inf));lat=1 if ((sett-inf+np.pi)%(2*np.pi)-np.pi)<0 else -1
np.random.seed(2)
for i,u in enumerate(np.linspace(.14,.93,15)): # muscoli pettinati: dalla cresta verso l'anulus, lato laterale
    a=cc[int(u*(len(cc)-1))];z=TV_(inf+lat*(.35+(1-u)*2.35));q=a+(z-a)*np.linspace(.02,.72+.08*np.random.rand(),24)[:,None]+(nT*0);q+=np.sin(np.linspace(0,np.pi,24))[:,None]*un(np.cross(z-a,nT))*np.random.uniform(-1.5,1.5);q,_=SRA(q);rilievo('CT',SRA,q,np.linspace(3.2,2.0,len(res(q))),1.9,7,.12)
    if i%2: # biforcazione
        m=q[9];z2=TV_(inf+lat*(.35+(1-u)*2.35+.16));q2,_=SRA(m+(z2-m)*np.linspace(0,.66,16)[:,None]);rilievo('CT',SRA,q2,2.1,1.4,7,.12)
# valvola di Eustachio: lamina sottile che si alza dal bordo anteriore della cava
def lembo(id,S,path,H,lean=0,towards=None):
    c=res(path);c,n=S(c);c=gaussian_filter1d(c,1.5,axis=0);n=un(gaussian_filter1d(n,3,axis=0));u=np.linspace(0,1,len(c));h=H*np.sin(np.pi*u)**.6*(1+.08*np.sin(u*23));v=np.linspace(0,1,9);dirv=n if towards is None else un(n*lean+un(towards-c)*(1-lean))
    g=c[:,None]+(n[:,None]*(1-v[None,:,None])*.5+dirv[:,None]*(.5+.5*v[None,:,None]))*(h[:,None]*v[None])[...,None]-0;met(id,'f',g+n[:,None]*.2,np.ones(g.shape[:2]));lin(id,g[:,-1]+n*.2,.32,3)
lembo('EV',SRA,L['EV'][0],7.5)
# seno coronarico: orlo e valvola di Tebesio
CS=CSos;nC=-un(SRA(CS[None])[1][0]*0+un(A(.8,-.1,.3)));cs=polare(CS,A(-.8,.1,-.3),4.3,7.6,7,40);g,n=SRA(cs);g=gl(g,(.6,1),True);n=un(gl(n,(1,2),True));r=np.linspace(0,1,7)[:,None];met('CSO','t',g+n*(.3+1.7*np.exp(-((r-.35)/.3)**2))[...,None],np.ones(g.shape[:2]),True)
o=g[1];cen=o.mean(0);nn=un(n.mean((0,1)));k=np.argsort(-(o-cen)@un(A(0,-1,-.4)))[0];ar=o[(np.arange(k-10,k+11))%len(o)];v=np.linspace(0,1,8)[None,:,None];sm_=np.sin(np.linspace(0,np.pi,21))[:,None,None]**.7;met('CSO','f',ar[:,None]+(cen-ar)[:,None]*v*1.05*sm_+nn*(.9+1.3*np.sin(v*2.2))*sm_,np.ones((21,8)))
# fossa ovale: limbo rilevato a ferro di cavallo e membrana sottile
fc,fn=SRA(A(-24,8,-22)[None]);fo=polare(fc[0],fn[0],0.4,11.5,16,56);g,n=SRA(fo);g=gl(g,(1,1),True);n=un(gl(n,(2,2),True));r=np.linspace(.4,11.5,16)[:,None]/7.5;up=((fo-fc[0])@A(0,1,0))/np.maximum(np.linalg.norm(fo-fc[0],axis=-1),1e-3)
met('FO','t',g+n*(.3+2.6*np.exp(-((r-1.12)/.2)**2)*(.35+.65*ss(-.8,.2,up)))[...,None],np.ones(g.shape[:2]),True);mb=(g+n*.85)[:10];met('FO','z',mb,np.ones(mb.shape[:2]),True,2)
# istmo cavo-tricuspidale: area tra anulus e cava, con linea centrale
iva=vR[(T(iv_:=P['inferior_vena_cava_a'][0]).query(vR)[0]<2.5)]
arT=np.array([TV_(inf+x) for x in np.linspace(-.62,.62,24)]);c0=iva.mean(0);cl=np.array([iva[np.argmin(np.linalg.norm(iva-(p+(c0-p)*.55),axis=1))] for p in arT]);cl=gaussian_filter1d(cl,3,axis=0)
g=zona('CTI',SRA,ruled(arT,cl,30,18),1);m=L['CTI'][0];m,n=SRA(m);lin('CTI',m+n*1.1,.6,1)
# triangolo di Koch: area, tendine di Todaro, via lenta e via rapida
a1,a2=L['KOCH'][0],L['KOCH'][1][::-1];zona('KOCH',SRA,ruled(a1,a2,26,16),0);t_,n=SRA(res(a2));t_=gaussian_filter1d(t_,1.5,axis=0);lin('KOCH',t_+n*1.1,.7,3)
ap,cT=a1[0],a1[-1];kt=lambda s,w:SRA((res(a1,n=50)[int(s*49)]*(1-w)+res(a2,n=50)[int(s*49)]*w)[None])
for id,s,w,rr,c in(('VIAL',.70,.32,4.2,1),('VIAR',.12,.75,3.0,4)):
    p,n=kt(s,w);q=polare(p[0],n[0],.2,rr,6,30);z_=zona(id,SRA,q+0,c,False,True);z2=F[id][-1];lin(id,np.vstack([z_[-1],z_[-1][:1]]),.32,c)
# --- atrio sinistro
def antro(id,ring_):
    c=ring_[:-1].mean(0);n=np.linalg.svd(ring_-c)[2][2];R=np.linalg.norm(ring_-c,axis=1).mean();g,nn=SLA(polare(c,n,R*1.0,R*1.75,8,48));g=gl(g,(1,1.5),True)+un(gl(nn,(1,2),True))*Z;met(id,'z',g,np.ones(g.shape[:2]),True);lin(id,np.vstack([g[0],g[0][:1]]),.5);lin(id,np.vstack([g[-1],g[-1][:1]]),.25);return c
cv_=[antro(i,r) for i in('PVL','PVR') for r in L[i]]
rilievo('RIDGE',SLA,L['RIDGE'][0],8,3.4)
for id,w in(('ROOF',7),('MI',7)):
    g,n,u,s=strip(SLA,L[id][0],w,9);g=g+n*Z;met(id,'z',g,np.ones(g.shape[:2]),False,1);lin(id,g[:,0],.3,1);lin(id,g[:,-1],.3,1);lin(id,g[:,4]+n[:,4]*.2,.5,1)
r=res(L['ROOF'][0],n=30)[4:-4];lo_=cv_[1]+(cv_[3]-cv_[1])*np.linspace(.16,.84,22)[:,None];zona('PWALL',SLA,ruled(r+A(0,-3,-2),lo_,28,20),0)
v=res(L['VOM'][0]);F['VOM']=[['v',np.round(v,2).ravel().tolist(),np.round(np.linspace(1.15,.45,len(v)),2).tolist(),0]]
for i,dx in((8,A(3,4,3)),(14,A(-4,3,-3)),(19,A(4,5,2))): q=res(np.array([v[i],v[i]+dx*.6+A(.4,0,0),v[i]+dx*1.3]),.8);F['VOM'].append(['v',np.round(q,2).ravel().tolist(),np.round(np.linspace(.5,.2,len(q)),2).tolist(),0])
# --- radice aortica: seni di Valsalva con il bordo a corona
av=P['aortic_valve'][0];ac=(av.min(0)+av.max(0))/2;up=un(P['ascending_aorta'][0].mean(0)-ac);f_=lambda p:un((p-ac)-((p-ac)@up)*up);uR=f_(A(-15.9,24.1,.7));uL=f_(A(-6.7,34.4,-12.1));uN=un(-(uR+uL));Rr=np.percentile(np.linalg.norm((av-ac)-((av-ac)@up)[:,None]*up,axis=1),80);print('radice aortica r',Rr)
e1=uR;e2=np.cross(up,e1);an_=lambda q:np.arctan2(q@e2,q@e1);tre=sorted([(an_(x)%(2*np.pi),i) for x,i in((uR,'RCC'),(uL,'LCC'),(uN,'NCC'))])
for j,(a,i) in enumerate(tre):
    lo2=(tre[j-1][0]-(2*np.pi if j==0 else 0)+a)/2;hi=(tre[(j+1)%3][0]+(2*np.pi if j==2 else 0)+a)/2;x=np.linspace(0,1,26);ph=lo2+(hi-lo2)*(.02+.96*x);z0=-6+13*np.abs(2*x-1)**2.2;z1=9.;v=np.linspace(0,1,14);z=z0[:,None]+(z1-z0[:,None])*v[None];rr=(Rr+.8)*(1+.13*np.sin(np.pi*np.clip((z+6)/16,0,1))*np.sin(np.pi*x)[:,None])
    zona(i,None,ac+up*z[...,None]+(np.cos(ph)[:,None,None]*e1+np.sin(ph)[:,None,None]*e2)*rr[...,None],{'RCC':5,'LCC':6,'NCC':7}[i])
mv=P['mitral_valve'][0];dn=un(uN+uL);top=ac+dn*Rr-up*4;w=un(np.cross(dn,up));p1=np.array([top+w*x-up*0+up*(abs(x)/9)**2*3 for x in np.linspace(-9,9,14)]);mi=np.array([mv[np.argmin(np.linalg.norm(mv-(p-up*6),axis=1))] for p in p1]);zona('AMC',None,ruled(p1,gaussian_filter1d(mi,2,axis=0),16,8),2)
ms=A(-13,8.5,-5);r_=L['MS'][0];zona('MS',None,polare(r_[:-1].mean(0),A(-.7,.1,.6),.2,3.6,6,30),2,True,True)
# --- ventricoli
pv=P['pulmonary_valve'][0].mean(0);ax_=un(A(0,1,-.15)+A(-.1,0,0));rows=[]
for s in np.linspace(-3,-24,16): rows.append(polare(pv+A(-1,0,4)*(-s/11)+ax_*s*.95+0,ax_,12,12,1,44)[0])
zona('RVOT',SRV,np.array(rows),0,True,True,1.5)
b_=L['SUM'][0][:-1];c=b_.mean(0);cS=A(16,-6,8);k=np.linspace(.03,1,9)[:,None,None];g=c+(b_[None]-c)*k;g+=un(g-cS)*((1-k**2)*2.4+1.2);zona('SUM',None,g,0,True,True)
print({k:len(v) for k,v in F.items()});open('../dati-reperi.js','w').write('// Reperi elettrofisiologici come superfici: forma ricostruita sulla geometria HuBMAP/HRA (CC BY 4.0). Generato da strumenti/reperi.py\nCUORE.forme='+json.dumps(F,separators=(',',':'))+';')
