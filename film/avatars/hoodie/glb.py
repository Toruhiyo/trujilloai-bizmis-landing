import numpy as np
from pygltflib import GLTF2
T={5121:np.uint8,5123:np.uint16,5125:np.uint32,5126:np.float32,5120:np.int8,5122:np.int16}; N={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(g,i):
    a=g.accessors[i]; bv=g.bufferViews[a.bufferView]; blob=g.binary_blob(); t=T[a.componentType]; n=N[a.type]; off=(bv.byteOffset or 0)+(a.byteOffset or 0); sz=np.dtype(t).itemsize*n
    if bv.byteStride and bv.byteStride!=sz:
        raw=np.frombuffer(blob,np.uint8,offset=off,count=bv.byteStride*(a.count-1)+sz); idx=np.arange(a.count)[:,None]*bv.byteStride+np.arange(sz); d=raw[idx].tobytes(); arr=np.frombuffer(d,t)
    else: arr=np.frombuffer(blob,t,offset=off,count=a.count*n)
    return arr.reshape(-1,n) if n>1 else arr
def meshes(path):
    g=GLTF2().load(path); out={}
    for m in g.meshes:
        for p in m.primitives:
            A=p.attributes; out[g.materials[p.material].name]={k:acc(g,getattr(A,k)) for k in ['POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0','COLOR_0'] if getattr(A,k,None) is not None}|{'idx':acc(g,p.indices).reshape(-1,3).astype(int)}
    return g,out
