import json,struct,numpy as np
S='./'
def load(p):
    b=open(p,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);B=b[28+n:]
    def acc(i):
        a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0)
        dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];c={'SCALAR':1,'VEC3':3}[a['type']]
        assert v.get('byteStride') in(None,np.dtype(dt).itemsize*c)
        return np.frombuffer(B,dt,a['count']*c,o).reshape(-1,c)
    r={}
    for x in j['nodes']:
        if 'mesh' in x:
            V=[];F=[];k=0
            for q in j['meshes'][x['mesh']]['primitives']:
                p=acc(q['attributes']['POSITION']);f=acc(q['indices']).reshape(-1,3).astype(int);V.append(p);F.append(f+k);k+=len(p)
            r[x['name'][5:]]=(np.vstack(V).astype(float),np.vstack(F))
    return r
