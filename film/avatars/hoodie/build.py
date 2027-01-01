"""The hood, sewn instead of sculpted: one strip of cloth from one tip in front, round the neck, to the other. Clean rows
along it, so its edges are even: an outer face with a soft fold, a stitched hem along the edge, the rolled edge, the inside.
Both tips end on the neck seam, one over the other. Eyelets in the hem, cords out of them."""
import numpy as np, trimesh
from scipy.interpolate import CubicSpline, PchipInterpolator
from space import *
H=mh['UPPERBODY_Shirt']; P=m(H['POSITION'].astype(float)); AZ=-.275
# the old rim showed as a second collar inside the V: the neckline comes down in front, under the crossing
ang=np.degrees(np.arctan2(P[:,0],P[:,2]-AZ)); f_=np.clip((70-np.abs(ang))/40,0,1); f_=f_*f_*(3-2*f_); up=np.clip((P[:,1]+.20)/.075,0,1); near=np.hypot(P[:,0],P[:,2]-AZ)<.235
P[:,1]-=np.where(near,.050*f_*up**1.5,0)
g_=np.clip((100-np.abs(ang))/45,0,1); rim=np.clip((P[:,1]+.215)/.05,0,1)*g_*(np.hypot(P[:,0],P[:,2]-AZ)<.27); d_=np.c_[P[:,0],0*P[:,0],P[:,2]-AZ]; d_/=np.linalg.norm(d_,axis=1)[:,None]; REST=P-d_*(.016*rim)[:,None]; P-=d_*(.030*rim)[:,None]; P[:,1]-=.012*rim*(1-f_)   # the hood rests on REST; the old rim goes further in
cloth=trimesh.Trimesh(P,H['idx'],process=False)
rest=trimesh.Trimesh(REST,H['idx'],process=False)
def chest(x,y):
    y=np.minimum(y,-.172); o=np.c_[x,y,np.full(len(x),.5)]; loc,i,_=rest.ray.intersects_location(o,np.tile([0,0,-1.],(len(x),1)),multiple_hits=False); z=np.full(len(x),-.09); z[i]=loc[:,2]; return z
def collar(t): return -.0585-.0585*np.cos(t)
def side(s,over):
    """control points from the back's middle to one tip: base, edge, thickness"""
    t=np.radians([180,158,136,114,92,72,54]); b=(1-np.cos(t))/2; w=np.sin(t)**2
    base=np.c_[(.212+.012*w+.018*b)*np.sin(t),collar(t)-.020+.002*b,AZ+(.212+.012*w+.018*b)*np.cos(t)*.97]
    edge=np.c_[(.190+.014*w+.006*b)*np.sin(t),collar(t)+.022+.026*w+.030*b,AZ+(.190+.014*w+.006*b)*np.cos(t)*.97]
    tb=np.array([(.136,-.146),(.086,-.174),(.034,-.193),(-.014,-.198),(-.046,-.196)]); te=np.array([(.106,-.086),(.068,-.113),(.028,-.145),(-.012,-.166),(-.040,-.172)])
    zb=chest(tb[:,0],tb[:,1]); ze=chest(te[:,0],te[:,1]); L=over*np.array([.1,.6,1,1.02,1.0])
    base=np.r_[base,np.c_[tb,zb-.004+L]]; edge=np.r_[edge,np.c_[te,np.array([-.006,.006,.008,.0085,.0085])+ze+L+over*np.array([0,0,.1,.35,.40])]]
    th=np.r_[1.0+.15*w+.1*b,[.97,.90,.80,.72,.68]]
    base[:,0]*=s; edge[:,0]*=s; return base,edge,th
Lb,Le,Lt=side(-1,.0155); Rb,Re,Rt=side(1,.0)
B=np.r_[Lb[::-1],Rb[1:]]; E=np.r_[Le[::-1],Re[1:]]; T=np.r_[Lt[::-1],Rt[1:]]
s=np.r_[0,np.cumsum(np.linalg.norm(np.diff((B+E)/2,axis=0),axis=1))]; n=132
u=np.interp(np.linspace(0,1,n),[0,.08,.17,.83,.92,1],[0,.0115,.09*s[-1],.91*s[-1],s[-1]-.0115,s[-1]]); B=CubicSpline(s,B)(u); E=CubicSpline(s,E)(u); T=PchipInterpolator(s,T)(u)
tan=np.gradient((B+E)/2,axis=0); tan/=np.linalg.norm(tan,axis=1)[:,None]; upv=E-B; hgt=np.linalg.norm(upv,axis=1); uv_=upv/np.maximum(hgt,1e-6)[:,None]
N=np.cross(uv_,tan); N/=np.linalg.norm(N,axis=1)[:,None]; C=np.array([0,-.06,AZ]); flip=np.sign(((B+E)/2-C)@np.array([0,0,0])+np.einsum('ij,ij->i',(B+E)/2-C,N)); N*=np.median(flip)
from scipy.ndimage import gaussian_filter1d
N=gaussian_filter1d(N,4,axis=0,mode='nearest'); N/=np.linalg.norm(N,axis=1)[:,None]
# the section, base to edge outside and back inside: (along, out, shade)
SEAM=.74
out=[(-.16,.010,1),(-.02,.0185,1),(.12,.0225,1),(.26,.0225,1),(.40,.0205,1),(.52,.0190,1),(.62,.0182,1),(.69,.0172,1),(SEAM-.018,.0150,.80),(SEAM,.0128,.52),(SEAM+.018,.0152,.80),(.80,.0172,1),(.87,.0174,1),(.94,.0158,1)]
roll=[(1+.075*np.sin(a),.0118*np.cos(a)+.0005,1) for a in np.linspace(.25,np.pi-.25,7)]
ins=[(.94,-.0125,.96),(.84,-.0115,.9),(.66,-.0105,.84),(.42,-.010,.78),(.16,-.010,.7),(-.10,-.010,.65)]
sec=np.array(out+roll+ins); m_=len(sec); hs=np.maximum(hgt,.0165)
theta=np.degrees(np.arctan2((B[:,0]+E[:,0])/2,(B[:,2]+E[:,2])/2-AZ))
fold=.0050*np.exp(-((np.abs(theta)-96)/38)**2)   # over the shoulders the cloth gives: one soft crease
V=np.zeros((n,m_,3)); col=np.ones((n,m_))
end=np.minimum(u,s[-1]-u); cap=np.sqrt(np.clip(1-(1-np.clip(end/.0115,0,1))**2,0,1)); flat=np.clip(end/.02,0,1)   # the tips: a folded edge, rounded
for j,(q,o,c) in enumerate(sec):
    sag=fold*np.exp(-((q-(.44+.0006*(np.abs(theta)-96)))/.10)**2)*(1 if j<len(out) else 0)
    o2=o*flat+(1-flat)*np.sign(o)*min(abs(o),.0165) if abs(q-SEAM)>.03 else o*flat+(1-flat)*.0165
    V[:,j]=B+uv_*((.5+(q-.5)*(.66+.34*cap))*hs)[:,None]+N*(((o2*T)-sag)*cap)[:,None]; col[:,j]=c*flat+(1-flat)*max(c,.94)
V=V.reshape(-1,3); col=col.ravel(); F=[]
for i in range(n-1):
    for j in range(m_):
        k=(j+1)%m_; F+=[[i*m_+j,(i+1)*m_+j,i*m_+k],[i*m_+k,(i+1)*m_+j,(i+1)*m_+k]]
for i,r in ((0,1),(n-1,-1)):   # the tips, closed round
    c=V[i*m_:(i+1)*m_].mean(0); V=np.r_[V,[c]]; col=np.r_[col,.8]; e=len(V)-1
    for j in range(m_): k=(j+1)%m_; F.append([e,i*m_+j,i*m_+k][::r])
hood=trimesh.Trimesh(V,F,process=False)
if np.einsum('ij,ij->i',hood.face_normals,hood.triangles_center-np.array([0,-.06,AZ]))[:].mean()<0: hood.invert()
# --- eyelets and cords
def sweep(path,sides=12):
    p=path[:,:3]; t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; a0=np.array([1.,0,0]); w=np.cross(t,a0); w/=np.linalg.norm(w,axis=1)[:,None]; q=np.cross(w,t); a=np.linspace(0,2*np.pi,sides,endpoint=False)
    X=(p[:,None]+path[:,3][:,None,None]*(np.cos(a)[None,:,None]*q[:,None]+np.sin(a)[None,:,None]*w[:,None])).reshape(-1,3); k=len(p); G=[]
    for i in range(k-1):
        for j in range(sides): z=(j+1)%sides; G+=[[i*sides+j,i*sides+z,(i+1)*sides+j],[i*sides+z,(i+1)*sides+z,(i+1)*sides+j]]
    X=np.r_[X,p[:1],p[-1:]]; e=len(X)
    for j in range(sides): z=(j+1)%sides; G+=[[e-2,z,j],[e-1,(k-1)*sides+j,(k-1)*sides+z]]
    r=trimesh.Trimesh(X,G,process=False); r.fix_normals(); return r
both=trimesh.util.concatenate([cloth,hood])
def front(x,y): o=np.c_[x,y,np.full(len(x),.5)]; loc,i,_=both.ray.intersects_location(o,np.tile([0,0,-1.],(len(x),1)),multiple_hits=False); z=np.zeros(len(x)); z[i]=loc[:,2]; return z
parts=[]; holes=[]; qe=.872; je=int(np.argmin(np.abs(np.array([o[0] for o in out])-qe)))
for sgn,yend in ((1,-.268),(-1,-.256)):
    half=np.arange(n)[np.sign(B[:,0]+E[:,0])==sgn]; row=V[:n*m_].reshape(n,m_,3)[:,je]; i=half[np.argmin(np.abs(np.abs(row[half,0])-.066)+10*(row[half,2]<-.2))]; c=row[i]; nn=N[i]
    R=trimesh.geometry.align_vectors([0,0,1],nn); tor=trimesh.creation.torus(.0108,.0030,major_sections=24,minor_sections=10); tor.apply_transform(R); tor.apply_translation(c+nn*.0006); parts.append(tor)
    disc=trimesh.creation.cylinder(radius=.0100,height=.0012,sections=24); disc.apply_transform(R); disc.apply_translation(c+nn*.0006); holes.append(disc)
    k=40; h=np.linspace(0,1,k); y=c[1]-.001+(yend-c[1])*h; x=c[0]-sgn*.004*h+sgn*.007*np.sin(h*np.pi); z=front(x,y)+.0064; z[0]=c[2]+nn[2]*.004
    hull=[]   # a cord under its own weight: taut over what sticks out, resting below
    for p in zip(h,z):
        while len(hull)>1 and (hull[-1][1]-hull[-2][1])*(p[0]-hull[-2][0])<=(p[1]-hull[-2][1])*(hull[-1][0]-hull[-2][0]): hull.pop()
        hull.append(p)
    hull=np.array(hull); z=gaussian_filter1d(np.interp(h,hull[:,0],hull[:,1]),3.5,mode='nearest')+.0008; z[0]-=.008
    parts.append(sweep(np.c_[x,y,z,np.full(k,.0062)])); l=np.linspace(0,1,13); w_=(1-np.abs(2*l-1)**5)**.5
    parts.append(sweep(np.c_[np.full(13,x[-1]),yend+.004-.032*l,np.full(13,z[-1]+.0012),np.maximum(.0088*w_,.002)]))
cords=trimesh.util.concatenate(parts); nh=len(hood.vertices); hood=trimesh.util.concatenate([hood]+holes); col=np.r_[col,np.full(len(hood.vertices)-nh,.10)]
np.save('hood-col.npy',col); np.save('cloth-P.npy',P); hood.export('new-hood.ply',vertex_normal=False); cords.export('new-cords.ply'); cloth.export('now-hood.ply'); print(len(hood.vertices),len(hood.faces),len(cords.faces))
