# Lembi valvolari fuori dal muscolo: sposta riposo, chiusura e apertura verso l'asse della valvola finché il lembo resta nella cavità.
# Uso: node lembi-leggi.js > raw.json && python3 lembi.py raw.json   (scrive ../dati-lembi.js)
import json,base64,sys,numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
o=json.load(open(sys.argv[1]));D=lambda s,t:np.frombuffer(base64.b64decode(s),t)
P={k:(D(a,'<i2').reshape(-1,3)/100.,D(b,'<u2').reshape(-1,3).astype(int)) for k,(a,b) in o['p'].items()}
MURI=[k for k in P if 'valve' not in k and 'papill' not in k and 'aorta' not in k]
AX={'mitral_valve':[.47,-.39,.79],'tricuspid_valve':[.77,-.12,.63],'aortic_valve':P['ascending_aorta'][0].mean(0)-P['aortic_valve'][0].mean(0),'pulmonary_valve':[-.22,.6,-.75]}
h=.4;GIOCO=.7
def pieno(v,f,lo,n): # voxel interni: parità degli attraversamenti lungo z
    T=(v[f]-lo)/h+1e-4*np.array([.37,.61,0]);X=np.zeros((n[0],n[1],n[2]+1),np.int32)
    for t in T:
        a,b=np.ceil(t[:,:2].min(0)).astype(int),np.floor(t[:,:2].max(0)).astype(int);a=np.maximum(a,0);b=np.minimum(b,n[:2]-1)
        if (b<a).any(): continue
        i,j=np.mgrid[a[0]:b[0]+1,a[1]:b[1]+1];d1,d2=t[1]-t[0],t[2]-t[0];q=d1[0]*d2[1]-d1[1]*d2[0]
        if abs(q)<1e-12: continue
        x,y=i-t[0,0],j-t[0,1];u=(x*d2[1]-y*d2[0])/q;w=(d1[0]*y-d1[1]*x)/q;m=(u>=0)&(w>=0)&(u+w<=1)
        if m.any(): z=np.clip(np.ceil(t[0,2]+u*d1[2]+w*d2[2])[m],0,n[2]).astype(int);np.add.at(X,(i[m],j[m],z),1)
    return (np.cumsum(X,2)[:,:,:-1]%2)>0
OUT={}
for k,(c,a) in o['l'].items():
    v=P[k][0];dC,dO=[D(x,'<i2').reshape(-1,3)/100. for x in (c,a)];lo=v.min(0)-14;n=np.ceil((v.max(0)+14-lo)/h).astype(int)
    occ=np.zeros(n,bool)
    for q in MURI: occ|=pieno(*P[q],lo,n)
    sd=(nd.distance_transform_edt(~occ)-nd.distance_transform_edt(occ))*h
    S=lambda x:nd.map_coordinates(sd,((x-lo)/h).T,order=1,mode='nearest')
    ax=np.array(AX[k],float);ax/=np.linalg.norm(ax);m=np.linalg.norm(dC,axis=1)+np.linalg.norm(dO,axis=1);cen=v[m<1].mean(0) if (m<1).sum()>20 else v.mean(0)
    g=np.clip((m-.4)/3,0,1);g=g*g*(3-2*g);NB=cKDTree(v).query_ball_point(v,2.2) # l'anulus resta inserito nella parete
    amp,_=nd.label(sd>1.6);i=tuple(np.clip(np.round((cen+np.outer(np.arange(-6,7),ax)-lo)/h).astype(int),0,n-1).T);z=[q for q in set(amp[i]) if q];cav=np.isin(amp,z)
    cav=(nd.distance_transform_edt(~cav)*h<=1.6-GIOCO+.3)&(sd>=GIOCO);print(k,'cavità: parti',len(z),'tocca il bordo della griglia',bool(cav[0,0,0]|cav[-1,-1,-1]|cav[0,-1,0]|cav[-1,0,0]))
    dist,ix=nd.distance_transform_edt(~cav,return_indices=True)
    def fuori(x,giri=14): # verso il punto libero più vicino della cavità, a piccoli passi lisci
        x=x.copy()
        for q in range(giri):
            j=np.clip(np.round((x-lo)/h).astype(int),0,n-1);d=(ix[:,j[:,0],j[:,1],j[:,2]].T-j)*h*g[:,None];l=np.linalg.norm(d,axis=1)
            if l.max()<.3: break
            for _ in range(2 if q<giri-4 else 1): d=np.array([d[i].mean(0) for i in NB])
            x=x+d*(1.3 if q<giri-4 else 1)*g[:,None]
        return x
    def rad(x): r=x-cen;r=r-np.outer(r@ax,ax);l=np.linalg.norm(r,axis=1);return r/np.maximum(l,1e-6)[:,None],l
    def dentro(x,giri=4): # rientro radiale minimo verso l'asse, liscio
        x=x.copy()
        for _ in range(giri):
            e,l=rad(x);s=np.zeros(len(x));lib=S(x)>=GIOCO
            for t in np.arange(.2,9,.2):
                y=x-e*np.minimum(t,l*.7)[:,None];ok=~lib&(S(y)>=GIOCO);s[ok]=t;lib|=ok
            s*=g
            if s.max()<.15: break
            s=np.array([s[i].max() for i in NB])
            for _ in range(2): s=np.array([s[i].mean() for i in NB])
            x-=e*np.minimum(s*g,l*.7)[:,None]
        return x
    if k in ('tricuspid_valve','pulmonary_valve'): fuori=dentro # qui il punto libero più vicino può stare dall'altra parte della parete
    lb=g>.98;st=lambda x:(int((S(x[lb])<-.3).sum()),round(float(-S(x[lb]).min()),1))
    prima=[st(v+dC),st(v),st(v+dO/2),st(v+dO)]
    r=fuori(v);C=fuori(v+dC);A=fuori(v+dO)
    for _ in range(2): # anche a metà corsa
        for f in (.5,.75): y=r+(A-r)*f;A=A+(fuori(y,1 if fuori is dentro else 4)-y)/f
    print(k,'mobili',lb.sum(),'prima C/R/½/A',prima,'dopo',[st(C),st(r),st((r+A)/2),st(A)],'spostamento max',np.linalg.norm(A-v-dO,axis=1).max().round(1),flush=True)
    b=lambda x:base64.b64encode((x*100).round().astype('<i2').tobytes()).decode();OUT[k]=[b(r),b(C-r),b(A-r)]
open(__file__.rsplit('/',1)[0]+'/../dati-lembi.js' if '/' in __file__ else '../dati-lembi.js','w').write('// Lembi valvolari corretti perché non entrino nel muscolo. Geometria: HuBMAP/HRA (CC BY 4.0), movimento schematico. Generato da strumenti/lembi.py\n'+'\n'.join('CUORE.sost["%s"]="%s";CUORE.lembi["%s"]=%s;'%(k,r,k,json.dumps([c,a])) for k,(r,c,a) in OUT.items())+'\n')
