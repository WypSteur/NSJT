"""Independent complete finite 3D segment/triangle clipping in metric units."""
import numpy as np
def interval(seg,tri,tol=1e-7):
 n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);area=np.linalg.norm(n)
 if area<=1e-12:return None
 n/=area
 if np.max(abs((seg-tri[0])@n))>tol:return None
 keep=[i for i in range(3)if i!=np.argmax(abs(n))]
 uv=np.linalg.solve((tri[1:,keep]-tri[0,keep]).T,(seg[:,keep]-tri[0,keep]).T).T;w=np.c_[1-uv.sum(1),uv];lo=0.;hi=1.
 for k in range(3):
  eps=tol*np.linalg.norm(tri[(k+2)%3]-tri[(k+1)%3])/area;d=w[1,k]-w[0,k]
  if abs(d)<1e-20:
   if w[0,k]<-eps:return None
  elif d>0:lo=max(lo,(-eps-w[0,k])/d)
  else:hi=min(hi,(-eps-w[0,k])/d)
 return [max(0.,lo),min(1.,hi)]if lo<hi else None
def union(rows):
 out=[]
 for a,b in sorted(rows):
  if b<=a:continue
  if out and a<=out[-1][1]+1e-12:out[-1][1]=max(out[-1][1],b)
  else:out.append([a,b])
 return out
