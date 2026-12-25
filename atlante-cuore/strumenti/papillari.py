# Muscoli papillari con la base fusa nella parete e corde tendinee fino al margine libero dei lembi (schematiche).
# Uso: node lembi-leggi.js dopo > raw.json && python3 papillari.py raw.json   (scrive ../dati-papillari.js)
import sys,trimesh,fast_simplification as fs
from griglia import *
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
P,o=leggi(sys.argv[1]);G=Griglia(P);h=G.h;cav,_=cavita(G)
VS='heart_left_ventricle';VD='heart_right_ventricle';SE='interventricular_septum';pre='papillary_muscle_of_heart_'
LO={pre+'anterolateral':'mitral_valve',pre+'posteromedial':'mitral_valve',pre+'anterior':'tricuspid_valve',pre+'posterior':'tricuspid_valve',pre+'medial':'tricuspid_valve'}
AX={'mitral_valve':np.array([.47,-.39,.79]),'tricuspid_valve':np.array([.77,-.12,.63])}
LE={k:[D(x,'<i2').reshape(-1,3)/100. for x in o['l'][k]] for k in AX} # chiuso, aperto
ST={k:[P[k][0],P[k][0]+LE[k][0],P[k][0]+LE[k][1]] for k in AX}
sd=(nd.distance_transform_edt(~G.muro)-nd.distance_transform_edt(G.muro))*h
S=lambda x:nd.map_coordinates(sd,((x-G.lo)/h).T,order=1,mode='nearest')
par=np.argwhere(G.muro&nd.binary_dilation(cav))*h+G.lo;SC=P[SE][0].mean(0);OUT=[];TESTE={k:[] for k in AX}
for k,va in LO.items():
    v,f=P[k];vc=P[va][0].mean(0);c=v.mean(0);a=np.linalg.eigh(np.cov((v-c).T))[1][:,2]
    if a@(vc-c)<0: a=-a
    t=(v-c)@a;t0,L=t.min(),np.ptp(t);u=(t-t0)/L;B=np.linspace(0,1,13);mid=(B[1:]+B[:-1])/2
    cc=np.array([v[np.abs(u-m)<.09].mean(0) if (np.abs(u-m)<.09).sum()>3 else c+a*(t0+m*L-0) for m in mid]);rr=np.array([np.median(np.linalg.norm((v-q)-np.outer((v-q)@a,a),axis=1)[np.abs(u-m)<.12]) if (np.abs(u-m)<.12).any() else 2. for q,m in zip(cc,mid)])
    cc=nd.gaussian_filter1d(cc,1,axis=0,mode='nearest');rr=np.maximum(nd.gaussian_filter1d(rr,1,mode='nearest'),1.4)
    W=par
    if va=='mitral_valve': W=par[((par-c)@(c-SC)>0)] # parete libera, non il setto
    KW=cKDTree(W);d,i=KW.query(cc);base=mid<.5;w=(W[i]-cc)/np.maximum(d,.5)[:,None];w=nd.gaussian_filter1d(w,2,axis=0,mode='nearest');w/=np.linalg.norm(w,axis=1)[:,None]
    sp=np.maximum(d-rr*.55,0)*np.interp(mid,[0,.45,1],[1,.85,.3]);sp=nd.gaussian_filter1d(sp,1.5,mode='nearest') # il muscolo si accosta alla parete, più alla base che alla punta
    prima=d.min();sh=np.stack([np.interp(u,mid,(w*sp[:,None])[:,j]) for j in range(3)],1);v2=v+sh;cc=cc+w*sp[:,None];d,i=KW.query(cc)
    g=.4;lo=np.minimum(v2.min(0),W[i].min(0))-6;n=np.ceil((np.maximum(v2.max(0),W[i].max(0))+6-lo)/g).astype(int);occ=pieno(v2,f,lo,n,g);X=np.stack(np.meshgrid(*[np.arange(q)*g for q in n],indexing='ij'),-1)+lo
    def palla(p,r):
        a0=np.maximum(((p-r-lo)/g).astype(int),0);a1=np.minimum(((p+r-lo)/g).astype(int)+2,n);s=tuple(slice(x,y) for x,y in zip(a0,a1));occ[s]|=((X[s]-p)**2).sum(-1)<r*r
    qs=np.linspace(0,.55 if L>15 else .8,26)
    for q in qs: # radice: dal corpo del muscolo dentro la parete, più larga dove si impianta
        p=np.array([np.interp(q,mid,cc[:,j]) for j in range(3)]);dd,ii=KW.query(p);z=W[ii];e=(z-p)/max(dd,.3);r=np.interp(q,mid,rr)*np.interp(q,[0,qs[-1]*.7,qs[-1]],[1,.85,.35])
        for s in np.arange(0,1.001,.12): palla(p+(z+e*.9-p)*s,min(r*(.8+.3*s*s),5.5))
    pti=np.argwhere(occ)*g+lo;via=np.min([cKDTree(x).query(pti)[0] for x in ST[va]],0)<6;occ[tuple(np.argwhere(occ)[via].T)]=0
    q=np.argwhere(occ);occ[tuple(q[S(q*g+lo)<.1].T)]=0 # si ferma poco dentro la parete
    l,_=nd.label(occ);occ=l==np.bincount(l.ravel())[1:].argmax()+1
    m=marching_cubes(nd.gaussian_filter(np.pad(occ,3).astype(np.float32),1.7),.45);m=trimesh.Trimesh(m[0]*g+lo-3*g,m[1]);trimesh.smoothing.filter_taubin(m,iterations=10)
    y,z=fs.simplify(np.array(m.vertices,np.float32),np.array(m.faces),target_count=1700 if L>15 else 700);m=trimesh.Trimesh(y,z);m.fix_normals()
    if m.volume<0: m.invert()
    y,z=np.array(m.vertices),np.array(m.faces);T=D(o['p'][k][2],'<u2');T=T[cKDTree(v).query(y)[1]] if len(T) else T
    print(k[len(pre):],'distanza dalla parete prima %.1f mm, ora affonda di %.1f mm'%(prima,-S(y).min()),'punti nella parete',int((S(y)<0).sum()),'/',len(y),'chiuso',m.is_watertight)
    OUT.append('q("%s","%s","%s","%s");'%(k,b64((y*100).round().astype('<i2')),b64(z.astype('<u2')),b64(T.astype('<u2'))))
    # teste: punti più vicini alla valvola, distanziati
    tt=(y-y.mean(0))@a;N=np.array(m.vertex_normals);su=np.argsort(-tt);su=su[(S(y[su])>1)&(tt[su]>np.quantile(tt,.80))];T_=[]
    for i in su:
        if all(np.linalg.norm(y[i]-y[j])>3 for j in T_): T_.append(i)
        if len(T_)==3: break
    TESTE[va]+=[(y[i]-N[i]*.6,k) for i in T_]
def tubo(p,r,s=6):
    t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];u=np.cross(t[0],[.3,.5,.81]);u/=np.linalg.norm(u);R=[];n=len(p)
    for i in range(n):
        u=u-t[i]*(u@t[i]);u/=np.linalg.norm(u);w=np.cross(t[i],u);A=np.arange(s)/s*2*np.pi;R.append(p[i]+r[i]*(np.outer(np.cos(A),u)+np.outer(np.sin(A),w)))
    F=[[i*s+j,i*s+(j+1)%s,(i+1)*s+(j+1)%s] for i in range(n-1) for j in range(s)]+[[i*s+j,(i+1)*s+(j+1)%s,(i+1)*s+j] for i in range(n-1) for j in range(s)]+[[0,j+1,j] for j in range(1,s-1)]+[[(n-1)*s,(n-1)*s+j,(n-1)*s+j+1] for j in range(1,s-1)]
    return np.vstack(R),np.array(F),np.repeat(np.arange(n),s)
for va,ax in AX.items():
    v,f=P[va];ax=ax/np.linalg.norm(ax);dC,dO=LE[va];mob=np.linalg.norm(dC,axis=1)+np.linalg.norm(dO,axis=1);cen=v[mob<1].mean(0);x=v-cen;x=x-np.outer(x@ax,ax);u1=np.cross(ax,[0,0,1.]);u1/=np.linalg.norm(u1);u2=np.cross(ax,u1);th=np.arctan2(x@u2,x@u1);B=30;b_=((th+np.pi)/(2*np.pi)*B).astype(int)%B;alto=(v-cen)@ax
    orlo=[np.where((b_==j)&(mob>3))[0] for j in range(B)];orlo=[j[alto[j].argmax()] for j in orlo if len(j)] # margine libero: il punto più lontano dall'anulus
    te=np.array([t for t,_ in TESTE[va]]);V_,F_,C_,O_=[v],[f],[dC],[dO];tot=0;salt=0;CO=[];lungh=[]
    gruppi=[orlo[i:i+2] for i in range(0,len(orlo),2)];usate=np.zeros(len(te))
    for gr in gruppi:
        a=v[gr].mean(0);cost=np.linalg.norm(te-a,axis=1)+usate*2.5;fatto=False
        for it in np.argsort(cost)[:4]:
            t=te[it]
            def ok(d): # il fascio non deve attraversare il muscolo in nessuna posizione del lembo
                z=[t+(v[g]+d[g]-t)*s for g in gr for s in np.linspace(.12,1,12)];return S(np.array(z)).min()>.15
            if not (ok(dC*0) and ok(dC) and ok(dO)): continue
            nodo=.58;mC,mO=dC[gr].mean(0),dO[gr].mean(0);bi=t+(a-t)*nodo
            pezzi=[(np.linspace(t,bi,8),np.linspace(.42,.3,8),np.linspace(0,nodo,8)[:,None]*mC,np.linspace(0,nodo,8)[:,None]*mO)]
            for g in gr:
                s=np.linspace(0,1,7)[:,None];q=bi*(1-s)+v[g]*s;pezzi.append((q,np.linspace(.27,.2,7),mC*nodo*(1-s)+dC[g]*s,mO*nodo*(1-s)+dO[g]*s))
            for p,r,c1,o1 in pezzi:
                y,z,i=tubo(p,r);F_.append(z+sum(map(len,V_)));V_.append(y);C_.append(c1[i]);O_.append(o1[i])
            CO.append([sum(map(len,V_))]+[round(float(q),1) for q in t]);usate[it]+=1;tot+=2;fatto=True;lungh.append(np.linalg.norm(a-t));break
        salt+=not fatto
    y,z,c1,o1=map(np.vstack,(V_,F_,C_,O_));print(va,'corde',tot,'gruppi saltati',salt,'lunghezza mm',np.round([min(lungh),np.median(lungh),max(lungh)]),'vertici',len(v),'->',len(y))
    i2=lambda x:b64((x*100).round().astype('<i2'));OUT.append('q("%s","%s","%s","");CUORE.lembi["%s"]=["%s","%s"];(CUORE.corde||={})["%s"]={n:%d,g:%s};'%(va,i2(y),b64(z.astype('<u2')),va,i2(c1),i2(o1),va,len(v),json.dumps(CO,separators=(",",":"))))
open('../dati-papillari.js','w').write('// Papillari impiantati nella parete e corde tendinee schematiche. Geometria di partenza: HuBMAP/HRA (CC BY 4.0). Generato da strumenti/papillari.py\n{const q=(k,p,f,t)=>{const r=CUORE.parti.find(x=>x[0]===k);r[1]=p;r[2]=f;if(t)r[3]=t;delete CUORE.sost[k];};\n'+'\n'.join(OUT)+'}\n')
