"""Joins the new hood and cords to the published garment: bones' weights from the cloth under them, contact shade baked in the
vertex colours as the garment already has it, and no logo on them (uv v = 0). Writes hoodie-new.glb."""
import numpy as np, trimesh
from scipy.spatial import cKDTree
from pygltflib import *
from space import *
S_=mh['UPPERBODY_Shirt']; P0=m(S_['POSITION'].astype(float)); P=np.load('cloth-P.npy'); HC=np.load('hood-col.npy'); moved=np.linalg.norm(P-P0,axis=1)>1e-5; cloth=trimesh.Trimesh(P,S_['idx'],process=False)
hood=trimesh.load('new-hood.ply',process=False); cords=trimesh.load('new-cords.ply',process=False)
neck=trimesh.Trimesh(body('SkinNeck'),my['SkinNeck']['idx'],process=False); DARK=np.array([.30,.27,.32])
def normals(t,n=3):
    N=np.array(t.vertex_normals); e=t.edges_unique
    for _ in range(n):
        A=N.copy(); np.add.at(A,e[:,0],N[e[:,1]]); np.add.at(A,e[:,1],N[e[:,0]]); N=A/np.linalg.norm(A,axis=1)[:,None]
    return N
rng=np.random.default_rng(3); D=rng.normal(size=(96,3)); D/=np.linalg.norm(D,axis=1)[:,None]
def ao(V,N,scene,reach):
    hit=np.zeros(len(V)); tot=np.zeros(len(V))
    for d in D:
        c=N@d; w=np.maximum(c,0); k=np.where(c>.05)[0]; o=V[k]+N[k]*.0035
        loc,i,_=scene.ray.intersects_location(o,np.tile(d,(len(k),1)),multiple_hits=False); far=np.full(len(k),9.); far[i]=np.linalg.norm(loc-o[i],axis=1)
        tot[k]+=w[k]; hit[k]+=w[k]*np.clip(1-far/reach,0,1)
    return hit/np.maximum(tot,1e-6)
scene=trimesh.util.concatenate([cloth,hood,neck]); Nh=normals(hood,0); Nc=normals(cords,0)
def shade(a,g=1.25): a=np.clip(a*g,0,1)[:,None]; return np.c_[1-(1-DARK)*a,np.ones(len(a))].astype('f4')
Ch=shade(ao(hood.vertices,Nh,scene,.16)); Ch[:,:3]*=(.35+.65*HC)[:,None]; Cc=shade(ao(cords.vertices,Nc,scene,.05)*.6)
old=S_['COLOR_0'].copy(); d,_=cKDTree(hood.vertices).query(P); near=d<.07; No=S_['NORMAL'].astype(float); No/=np.linalg.norm(No,axis=1)[:,None]; No=No*FLIP; Nn=np.array(cloth.vertex_normals); Nn*=np.sign(np.einsum('ij,ij->i',Nn,No))[:,None]; No[moved]=Nn[moved]
extra=ao(P[near],No[near],hood,.10); old[near,:3]*=1-(1-DARK)*np.clip(extra*1.9,0,.9)[:,None]
tree=cKDTree(P)
def skin(V,k=6):
    d,i=tree.query(V,k=k); w=1/(d+.004); w/=w.sum(1)[:,None]; full=np.zeros((len(V),13))
    for c in range(k):
        for q in range(4): np.add.at(full,(np.arange(len(V)),S_['JOINTS_0'][i[:,c],q]),w[:,c]*S_['WEIGHTS_0'][i[:,c],q])
    J=np.argsort(-full,1)[:,:4]; W=np.take_along_axis(full,J,1); return J.astype('u1'),(W/W.sum(1)[:,None]).astype('f4')
Jh,Wh=skin(hood.vertices); Jc,Wc=skin(cords.vertices,4)
u=.5+hood.vertices[:,0]*.9
g=gh; blob=bytearray(g.binary_blob()); 
def add(a,target=None):
    while len(blob)%4: blob.append(0)
    g.bufferViews.append(BufferView(buffer=0,byteOffset=len(blob),byteLength=a.nbytes,target=target)); blob.extend(a.tobytes()); 
    ct={'float32':FLOAT,'uint8':UNSIGNED_BYTE,'uint16':UNSIGNED_SHORT}[a.dtype.name]; ty='SCALAR' if a.ndim==1 else f'VEC{a.shape[1]}'
    ac=Accessor(bufferView=len(g.bufferViews)-1,componentType=ct,count=len(a),type=ty)
    g.accessors.append(ac); return len(g.accessors)-1
def put(prim,at,idx):
    at['POSITION']=at['POSITION'].astype('f4')
    for k,a in at.items(): setattr(prim.attributes,k,add(np.ascontiguousarray(a),ARRAY_BUFFER))
    p=g.accessors[prim.attributes.POSITION]; p.min=at['POSITION'].min(0).tolist(); p.max=at['POSITION'].max(0).tolist(); prim.indices=add(idx.astype('u2').ravel(),ELEMENT_ARRAY_BUFFER)
prim={g.materials[p.material].name:p for q in g.meshes for p in q.primitives}; n=len(P)
put(prim['UPPERBODY_Shirt'],{'POSITION':np.r_[np.where(moved[:,None],unm(P),S_['POSITION'].astype(float)),unm(hood.vertices)],'NORMAL':np.r_[No*FLIP,Nh*FLIP].astype('f4'),'TEXCOORD_0':np.r_[S_['TEXCOORD_0'],np.c_[u,np.zeros(len(u))]].astype('f4'),
 'JOINTS_0':np.r_[S_['JOINTS_0'],Jh].astype('u1'),'WEIGHTS_0':np.r_[S_['WEIGHTS_0'],Wh].astype('f4'),'COLOR_0':np.r_[old,Ch].astype('f4')},np.r_[S_['idx'],hood.faces+n])
put(prim['UPPERBODY_Cords'],{'POSITION':unm(cords.vertices),'NORMAL':(Nc*FLIP).astype('f4'),'JOINTS_0':Jc,'WEIGHTS_0':Wc,'COLOR_0':Cc},np.asarray(cords.faces))
g.buffers[0].byteLength=len(blob); g.set_binary_blob(bytes(blob)); g.save('hoodie-new-raw.glb'); print('ok',n,len(hood.vertices))
