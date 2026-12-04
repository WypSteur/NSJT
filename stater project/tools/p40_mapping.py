"""Continuous regional geographic adapter; no nearest-route strip selection.

Positive oriented piecewise affine cells plus an affine convex boundary give a
single-valued homeomorphism on the triangulated convex domain. Route anchors
come from matched normalized chainage. Their residual field is attenuated only
as far as needed to prevent folds; the remaining mismatch is reported.
"""
from __future__ import annotations
import numpy as np
from scipy.spatial import Delaunay


def matched_anchors(frames, reference_xy, count=33):
    if count < 4:
        raise ValueError('At least four chainage anchors required')
    s=np.asarray([f['distance_m'] for f in frames],float)
    w=np.asarray([f['position'][:2] for f in frames],float)
    r=np.asarray(reference_xy,float)
    if len(s)<2 or np.any(np.diff(s)<=0) or not np.isfinite(w).all() or r.ndim!=2 or r.shape[1]!=2 or not np.isfinite(r).all():
        raise ValueError('Finite ordered route/reference required')
    r=r[np.r_[True,np.linalg.norm(np.diff(r,axis=0),axis=1)>1e-8]]
    rs=np.r_[0,np.cumsum(np.linalg.norm(np.diff(r,axis=0),axis=1))]
    if rs[-1]<=0:
        raise ValueError('Degenerate reference route')
    u=np.linspace(0,1,count)
    return (np.column_stack([np.interp(u*s[-1],s,w[:,i]) for i in range(2)]),
            np.column_stack([np.interp(u*rs[-1],rs,r[:,i]) for i in range(2)]))


class RegionalMapping:
    def __init__(self, world_anchors, source_anchors, bounds, *, minimum_jacobian=.02):
        w=np.asarray(world_anchors,float);r=np.asarray(source_anchors,float);b=np.asarray(bounds,float)
        if w.shape!=r.shape or w.ndim!=2 or w.shape[1]!=2 or len(w)<4 or b.shape!=(2,2) or not np.isfinite(np.r_[w.ravel(),r.ravel(),b.ravel()]).all():
            raise ValueError('Invalid finite anchor field')
        if np.any(b[0]>=b[1]) or np.any(w<=b[0]) or np.any(w>=b[1]):
            raise ValueError('Route anchors must be strictly inside regional boundary')
        if len(np.unique(w,axis=0))!=len(w):
            raise ValueError('Ambiguous duplicate world anchors')
        self.affine=np.linalg.lstsq(np.c_[w,np.ones(len(w))],r,rcond=None)[0]
        baseline_det=float(np.linalg.det(self.affine[:2]))
        if baseline_det<=minimum_jacobian:
            raise ValueError('Reference order is reversed, singular or ambiguous')
        # Convex rectangular boundary stays exactly affine at every attenuation.
        boundary=np.array([[b[0,0],b[0,1]],[b[1,0],b[0,1]],[b[1,0],b[1,1]],[b[0,0],b[1,1]]])
        self.world=np.r_[w,boundary];self.triangulation=Delaunay(self.world)
        base=np.c_[self.world,np.ones(len(self.world))]@self.affine
        target=np.r_[r,base[len(w):]]
        self.attempts=[]
        for alpha in np.linspace(1,0,101):
            source=base+alpha*(target-base)
            a=self.world[self.triangulation.simplices];c=source[self.triangulation.simplices]
            wa=np.stack((a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=2)
            ra=np.stack((c[:,1]-c[:,0],c[:,2]-c[:,0]),axis=2)
            jac=ra@np.linalg.inv(wa);det=np.linalg.det(jac)
            self.attempts.append({'residual_fraction':float(alpha),'minimum_jacobian':float(det.min())})
            if np.all(det>minimum_jacobian):
                self.source=source;self.alpha=float(alpha);self.jacobian=jac;self.determinants=det;break
        else:
            raise ValueError('No positive regional mapping')
        self.bounds=b;self.anchor_residual=np.linalg.norm(self.source[:len(w)]-r,axis=1)

    def sample(self,xy):
        p=np.asarray(xy,float)
        if p.ndim!=2 or p.shape[1]!=2 or not np.isfinite(p).all():
            raise ValueError('Finite Nx2 world queries required')
        cell=self.triangulation.find_simplex(p,tol=1e-10)
        if np.any(cell<0):
            raise ValueError('Query outside verified regional mapping')
        t=self.triangulation.transform[cell]
        first=np.einsum('nij,nj->ni',t[:,:2],p-t[:,2])
        weights=np.c_[first,1-first.sum(axis=1)]
        source=np.einsum('ni,nij->nj',weights,self.source[self.triangulation.simplices[cell]])
        return {'source_xy':source,'simplex':cell,'jacobian_determinant':self.determinants[cell],
                'confidence':np.full(len(p),max(0.,1-self.anchor_residual.max()/2000))}

    def report(self):
        return {'schema':'nsjt-p40-regional-mapping/1','method':'Continuous positive piecewise-affine regional field with affine convex boundary; no nearest-route selection',
                'anchor_count':len(self.world)-4,'matched_chainage_residual_fraction':self.alpha,
                'anchor_residual_source_metres_rms':float(np.sqrt(np.mean(self.anchor_residual**2))),
                'anchor_residual_source_metres_max':float(self.anchor_residual.max()),
                'minimum_jacobian':float(self.determinants.min()),'maximum_jacobian':float(self.determinants.max()),
                'orientation_and_local_fold_gate':'Passed','global_injectivity_basis':'All oriented triangle maps positive; triangulated disk has convex affine simple boundary',
                'world_bounds':self.bounds.tolist(),'attempts':self.attempts,
                'meaning':'Gameplay regional reference adaptation; not a surveyed parcel or exact geographic reconstruction'}

