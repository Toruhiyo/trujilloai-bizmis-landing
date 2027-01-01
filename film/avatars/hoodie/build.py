"""A hood for the 2.0 hoodie (Oriol 2027-01-01: "no está clar si te caputxa, els cordons estan com tallats a l'inici"):
the thick fold round the neck, its two edges crossed in front, the hem the cord runs in, eyelets, and cords out of them.
Works in the garment's bind space, so it goes on everybody. Writes hood.ply, cords.ply (and skin data for pack.py)."""
import numpy as np, trimesh
from scipy.spatial import cKDTree
from skimage import measure
import fast_simplification
from space import *
H=mh['UPPERBODY_Shirt']; P=m(H['POSITION'].astype(float)); cloth=trimesh.Trimesh(P,H['idx'],process=False)
AZ=-.275; rad=np.radians
def chest(x,y):   # the front surface at x, y
    y=np.minimum(y,-.126)   # above it is the neck's opening
    o=np.c_[x,y,np.full(len(x),.5)]; loc,i,_=cloth.ray.intersects_location(o,np.tile([0,0,-1.],(len(x),1)),multiple_hits=False); z=np.full(len(x),-.1); z[i]=loc[:,2]; return z
def collar(t): return -.0585-.0585*np.cos(t)          # the old rim's height: -.117 in front, 0 behind
def back(t): return (1-np.cos(t))/2
def ring(t,rr,dy): return np.c_[rr*np.sin(t),collar(t)+dy,AZ+rr*np.cos(t)*.97]
def smooth(path,n):   # Catmull-Rom-ish resample by chord length
    from scipy.interpolate import CubicSpline
    path=np.asarray(path); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path[:,:3],axis=0),axis=1))]; return CubicSpline(s,path)(np.linspace(0,s[-1],n))
# --- the fold: a sheet standing round the neck, thick where it rolls over the shoulders, a hem along its edge. Each side
# runs from the middle of the back to past the middle of the front, where one lies over the other and both sink in the chest
SEC=np.linspace(0,1,19); THICK=np.interp(SEC,[0,.35,.72,.86,1],[1,.80,.56,.52,.54])   # of the base radius, base to edge
def strip(side,lift):
    t=rad(np.linspace(180,40,26)); b=back(t); w=np.sin(t)**2
    wave=.0035*np.sin(t*4.2+side*.9)*w
    rr=.212+.010*w+.004*b; base=ring(t,rr+wave+.016*b,-.018+.002*b); rbase=.030+.006*w+.008*b
    edge=ring(t,.188+.016*w+.004*b+wave*.6,.022+.026*w+.030*b)
    base[:,0]*=side; edge[:,0]*=side
    def tail(pts): q=np.array(pts,float); return np.c_[q[:,0]*side,q[:,1],chest(q[:,0]*side,q[:,1])+q[:,2]+lift*q[:,3],q[:,4]]
    tb=tail([(.098,-.150,-.006,.5,.030),(.052,-.178,-.008,1,.026),(.008,-.205,-.010,1,.020),(-.030,-.226,-.016,.8,.013)])
    te=tail([(.082,-.092,.012,.5,1),(.040,-.124,.014,1,1),(-.004,-.158,.008,1,1),(-.046,-.190,-.010,.8,1)])
    B_=smooth(np.r_[np.c_[base,rbase],tb],260); E_=smooth(np.r_[np.c_[edge,np.ones(len(t))],te],260)
    pts=[np.c_[B_[:,:3]*(1-q)+E_[:,:3]*q,np.maximum(.0045,B_[:,3]*k_)] for q,k_ in zip(SEC,THICK)]
    return np.concatenate(pts)
A=strip(1,.0); B=strip(-1,.017)
# --- solid
h=.0034; lo=np.array([-.33,-.27,-.60]); hi=np.array([.33,.13,.05]); n=((hi-lo)/h).astype(int)
ax=[lo[i]+h*np.arange(n[i]) for i in range(3)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)
near=(np.hypot(G[:,0],G[:,2]-AZ)<.32)&(np.hypot(G[:,0],G[:,2]-AZ)>.12)
def tube(path):
    out=np.full(len(G),.05); d,i=cKDTree(path[:,:3]).query(G[near],k=16,workers=-1); out[near]=np.min(d-path[i,3],axis=1); return out
def su(a,b,k): u=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-u)+a*u-k*u*(1-u)
front=np.clip((G[:,2]+.16)/.05,0,1); k=.030*(1-front)+.0012
sdf=su(tube(A),tube(B),k)
from scipy.ndimage import gaussian_filter
sdf=gaussian_filter(sdf.reshape(n),1.3).ravel()
v,f,_,_=measure.marching_cubes(sdf.reshape(n),0,spacing=(h,)*3); v+=lo
hood=trimesh.Trimesh(v,f); hood=max(hood.split(only_watertight=False),key=lambda q:len(q.faces)); trimesh.smoothing.filter_taubin(hood,iterations=30)
# --- eyelets and cords, out of the hem
def sweep(path,sides=10):
    p=path[:,:3]; T=np.gradient(p,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; up=np.array([0,0,1.]); u=np.cross(T,up); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(u,T); a=np.linspace(0,2*np.pi,sides,endpoint=False)
    V=(p[:,None]+path[:,3][:,None,None]*(np.cos(a)[None,:,None]*u[:,None]+np.sin(a)[None,:,None]*w[:,None])).reshape(-1,3); m_=len(p); F=[]
    for i in range(m_-1):
        for j in range(sides):
            q=(j+1)%sides; F+=[[i*sides+j,i*sides+q,(i+1)*sides+j],[i*sides+q,(i+1)*sides+q,(i+1)*sides+j]]
    V=np.r_[V,p[:1],p[-1:]]; e=len(V)
    for j in range(sides): q=(j+1)%sides; F+=[[e-2,q,j],[e-1,(m_-1)*sides+j,(m_-1)*sides+q]]
    t=trimesh.Trimesh(V,F); t.fix_normals(); return t
both=trimesh.util.concatenate([cloth,hood])
def front_of(x,y):
    o=np.c_[x,y,np.full(len(x),.5)]; loc,i,_=both.ray.intersects_location(o,np.tile([0,0,-1.],(len(x),1)),multiple_hits=False); z=np.zeros(len(x)); z[i]=loc[:,2]; return z
parts=[]; holes=[]
for side,x0,x1,yend in [(1,.066,.064,-.262),(-1,-.060,-.056,-.248)]:
    y0=-.126; z0=front_of(np.array([x0]),np.array([y0]))[0]; c=np.array([x0,y0,z0])
    nn=hood.face_normals[hood.nearest.on_surface([c])[2][0]]
    ringm=trimesh.creation.torus(.0118,.0034,major_sections=20,minor_sections=8); ringm.apply_transform(trimesh.geometry.align_vectors([0,0,1],nn)); ringm.apply_translation(c+nn*.0015); parts.append(ringm)
    ys=np.linspace(y0,yend,26); s=np.linspace(0,1,26); xs=x0+(x1-x0)*s+side*.010*np.sin(s*np.pi)
    z=front_of(xs,ys)+.0062; z[0]=z0-.010; z[1]=z0+.0045; z[2:]=np.convolve(np.r_[z[2],z[2:],z[-1]],[.25,.5,.25],'valid')
    parts.append(sweep(np.c_[xs,ys,z,np.full(26,.0062)]))
    tip=np.c_[np.full(6,xs[-1]),yend-np.linspace(-.004,.030,6),np.full(6,z[-1]+.0008),[.0070,.0088,.0092,.0092,.0086,.0050]]; parts.append(sweep(tip))
cords=trimesh.util.concatenate(parts)
def deci(t,n): 
    if len(t.faces)<=n: return t
    v,f=fast_simplification.simplify(t.vertices.astype('f4'),t.faces.astype('i4'),target_count=n); return trimesh.Trimesh(v,f)
hood=deci(hood,6000); print('hood',len(hood.vertices),len(hood.faces),'cords',len(cords.vertices),len(cords.faces))
hood.export('new-hood.ply'); cords.export('new-cords.ply'); cloth.export('now-hood.ply')
