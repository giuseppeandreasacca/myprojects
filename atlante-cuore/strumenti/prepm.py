import sys;sys.path.insert(0,'.')
from geo import *;import trimesh,fast_simplification as fs,pickle
C=np.array([20.,473.,38.])
def clean(v,f,n):
    m=trimesh.Trimesh(v*1000-C,f,process=False);m.merge_vertices(merge_norm=True,merge_tex=True,digits_vertex=4)
    m.update_faces(m.nondegenerate_faces());m.remove_unreferenced_vertices()
    if len(m.faces)>n:
        a,b=fs.simplify(m.vertices.astype('f4'),m.faces,target_count=n);m=trimesh.Trimesh(a,b,process=True)
    return m
h=load('m/VH_M_Heart.glb');b=load('m/VH_M_Blood_Vasculature.glb')
P={k:clean(*h[k],9500 if k!='tricuspid_valve' else 6000) for k in h}
for k in [k for k in b if __import__('re').search('coronary|aortic_arch|ascending_aorta|descending_aorta_a|superior_vena_cava|inferior_vena_cava_a|pulmonary|cardiac|left_marg|right_marg|circumflex|descending_artery',k)]: P[k]=clean(*b[k],3000)
pickle.dump({k:(np.array(m.vertices),np.array(m.faces)) for k,m in P.items()},open('partsm.pkl','wb'))
json.dump({k:[m.vertices.round(2).ravel().tolist(),m.faces.ravel().tolist()] for k,m in P.items()},open('rawm.json','w'))
print(sum(len(m.faces) for m in P.values()),sum(len(m.vertices) for m in P.values()))
for k,m in P.items(): print(k,m.vertices.mean(0).round(1),m.is_watertight)
