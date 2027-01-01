"""Everything in the hoodie's own bind space, in metres: x sideways (0 = middle), y up, z towards the front."""
import numpy as np; from glb import *
S=0.000706733612; CX=1023.5
gh,mh=meshes('hoodie-raw.glb'); gy,my=meshes('yusuke-raw.glb')
def ibm(g,name):
    s=g.skins[0]; k=[g.nodes[j].name for j in s.joints].index(name); return acc(g,s.inverseBindMatrices)[k].reshape(4,4).T
M=np.linalg.inv(ibm(gh,'mixamorigNeck'))@ibm(gy,'mixamorigNeck')
FLIP=np.array([1,-1,-1])
def m(P): return (P-np.array([CX,0,0]))*S*FLIP
def unm(Q): return Q*FLIP/S+np.array([CX,0,0])
def body(k): P=my[k]['POSITION'].astype(float); return m((np.c_[P,np.ones(len(P))]@M.T)[:,:3])
