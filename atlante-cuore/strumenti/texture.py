# Texture dei tessuti, ripetibili sui bordi (1024 px = 55 mm). Sintetiche: rumore spettrale, lobuli di Voronoi, alberi vascolari cresciuti a caso.
import numpy as np,io,base64,json,sys
from PIL import Image,ImageDraw
from scipy.spatial import cKDTree
from scipy import ndimage as nd
N=1024;rng=np.random.default_rng(11);fy,fx=np.meshgrid(np.fft.fftfreq(N)*N,np.fft.fftfreq(N)*N,indexing='ij')
def noise(f0,b=1.6,ax=1.,ay=1.): # f0 = frequenza di taglio, b = pendenza, ax/ay = stiramento
    r=np.hypot(fx*ax,fy*ay);a=np.where(r<f0,1,(r/f0+1e-9)**-b)*(r>.5);n=np.fft.ifft2(np.fft.fft2(rng.standard_normal((N,N)))*a).real;return n/n.std()
u01=lambda n,k=1.:np.clip(.5+n*.5/k/1.6,0,1);ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def warp(i,k,s): # deformazione morbida
    y,x=np.mgrid[0:N,0:N];return nd.map_coordinates(i,[y+k*noise(s),x+k*noise(s)],order=1,mode='wrap')
def trees(n,w0,steps,pb=.045,jit=.16): # vasi che si ramificano; restituisce il profilo 0..1
    S=2;im=Image.new('L',(N*S,N*S));d=ImageDraw.Draw(im);st=[(rng.random()*N,rng.random()*N,rng.random()*6.28,w0*rng.uniform(.7,1.2),steps) for _ in range(n)]
    while st:
        x,y,a0,w,k=st.pop();c=0
        while k>0 and w>.55:
            c=.93*c+rng.normal(0,jit);a=a0+c;x2,y2=x+4*np.cos(a),y+4*np.sin(a)
            for ox in(-N,0,N):
                for oy in(-N,0,N):
                    if -40<x+ox<N+40 and -40<y+oy<N+40: d.line([((x+ox)*S,(y+oy)*S),((x2+ox)*S,(y2+oy)*S)],fill=int(min(255,110+45*w)),width=max(1,int(w*S)));
            x,y=x2%N,y2%N;w*=.994;k-=1
            if rng.random()<pb: st.append((x,y,a+rng.choice([-1,1])*rng.uniform(.5,1.1),w*rng.uniform(.5,.75),int(k*.7)));w*=.93
    return nd.gaussian_filter(np.asarray(im.resize((N,N),Image.LANCZOS),float)/255,.7,mode='wrap')
def cells(n,k=1.): # F2-F1 e numero di cella
    s=int(np.sqrt(n));g=(np.stack(np.meshgrid(np.arange(s),np.arange(s)),-1).reshape(-1,2)+rng.random((s*s,2))*.95)*N/s;t=cKDTree(g%N,boxsize=N);y,x=np.mgrid[0:N,0:N].astype(float)
    wx,wy=noise(9)*k*N/s*.13,noise(9)*k*N/s*.13;d,i=t.query(np.stack([(x+wx)%N,(y+wy)%N],-1).reshape(-1,2),k=2);return ((d[:,1]-d[:,0])*s/N).reshape(N,N),rng.random(s*s)[i[:,0]].reshape(N,N)
C=lambda *c:np.array(c,float);mix=lambda a,b,t:a+(b-a)*(t[...,None] if np.ndim(t)==2 else t)
big,med,fin=noise(3),noise(14),noise(90,1.2)
# --- muscolo sotto l'epicardio: fasci lungo x
fb=noise(24,2.2,ax=6);ff=noise(110,1.9,ax=8);y,x=np.mgrid[0:N,0:N];w1,w2=noise(2.5,4)*15,noise(2.5,4)*6
fb,ff=[nd.map_coordinates(q,[y+w1,x+w2],order=1,mode='wrap') for q in(fb,ff)]
gr=ss(.9,2.2,np.abs(nd.map_coordinates(noise(16,2.2,ax=9),[y+w1,x+w2],order=1,mode='wrap')))
va,vv=trees(9,3.6,190),trees(8,4.2,170);cap=trees(60,1.5,60,.07,.3)
E=mix(C(92,30,25),C(150,62,50),u01(fb*.6+ff*.7+big*.5,1.2));E=mix(E,C(168,92,78),ss(.4,2.2,fb*.6+ff*.9+big*.4)*.36);E=mix(E,C(66,17,18),gr*.45)
E=mix(E,C(196,138,118),ss(.7,2.4,big+med*.6)*.28) # velo connettivale
E=mix(E,C(104,14,16),np.clip(cap*1.3,0,1)*.55);E=mix(E,C(142,24,22),np.clip(va*1.5,0,1)*.8);E=mix(E,C(62,24,44),np.clip(vv*1.5,0,1)*.78);E*=(1+.05*fin)[...,None]
hE=fb*.4+ff*.4-gr*.9+va*3.2+vv*3.4+cap*.7+fin*.05
# --- grasso
e1,i1=cells(330);e2,i2=cells(1700);L1,L2=ss(0,.62,e1),ss(0,.6,e2);va,cp=trees(8,2.8,170),trees(50,1.3,60,.07,.3)
F=mix(C(196,142,72),C(236,203,136),u01(med*.6+big*.6)*.55+.25*i1+.2*i2);F=mix(C(158,88,46),F,.30+.42*L1+.28*L2);F=mix(F,C(246,226,178),ss(.6,2,noise(30))*.35);F=mix(F,C(190,92,62),ss(.4,2.2,noise(5))*.3)
F=mix(F,C(168,44,34),np.clip(cp*1.3,0,1)*.45);F=mix(F,C(150,30,28),np.clip(va*1.5,0,1)*.72);F*=(1+.03*fin)[...,None]
hF=L1*1.5+L2*.55+med*.45+va*1.2
# --- endocardio: superficie liscia, velata, con striature
fb=noise(20,1.6,ax=6);fb=nd.map_coordinates(fb,[y+w1,x+w2],order=1,mode='wrap');cp=trees(45,1.4,70,.07,.3)
D=mix(C(148,72,60),C(212,158,140),u01(fb*.6+med*.5+big*.4,1.1));D=mix(D,C(232,200,184),ss(.6,2.3,big+med*.7)*.5);D=mix(D,C(120,34,32),ss(.8,2.4,noise(7))*.35);D=mix(D,C(150,40,40),np.clip(cp*1.3,0,1)*.4);D*=(1+.03*fin)[...,None]
hD=fb*.5+med*.35+fin*.04
# --- parete dei vasi: avventizia chiara con vasa vasorum
fb=noise(34,1.5,ax=.3,ay=4);va,cp=trees(7,2.4,170),trees(60,1.3,70,.07,.3)
W=mix(C(188,150,130),C(232,208,190),u01(fb*.5+med*.6+big*.5,1.1));W=mix(W,C(240,226,206),ss(.7,2.2,med+big*.5)*.4);W=mix(W,C(202,160,96),ss(1.0,2.5,noise(8))*.4);W=mix(W,C(170,62,54),np.clip(cp*1.3,0,1)*.42);W=mix(W,C(150,38,36),np.clip(va*1.5,0,1)*.6);W*=(1+.025*fin)[...,None]
hW=fb*.35+med*.4+va*1.6+cp*.4
def enc(a,q=84):
    im=Image.fromarray(np.clip(a,0,255).astype(np.uint8));b=io.BytesIO();im.save(b,'JPEG',quality=q,subsampling=0 if q>85 else 2,optimize=True);return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode(),im
o={};ims=[]
for k,a in dict(E=E,F=F,D=D,W=W).items(): o[k],im=enc(a);ims.append(im)
H=[nd.gaussian_filter(h,.8,mode='wrap') for h in(hE,hF,hD,hW)];sc=[float(np.abs(h-h.mean()).max()/127) for h in H];q=[(h-h.mean())/s+128 for h,s in zip(H,sc)]
o['H1']=enc(np.stack([q[0],q[1],q[0]],-1),92)[0];o['H2']=enc(np.stack([q[2],q[3],q[2]],-1),92)[0];o['s']=sc
open('../dati-texture.js','w').write('// Texture sintetiche dei tessuti. Generato da strumenti/texture.py\nCUORE.tex='+json.dumps(o)+';');print({k:len(v)//1024 for k,v in o.items() if k!='s'},sc)
if len(sys.argv)>1:
    s=Image.new('RGB',(1640,820));[s.paste(im.crop((0,0,410*1,820)),(410*i,0)) for i,im in enumerate(ims)];s.save(sys.argv[1])
