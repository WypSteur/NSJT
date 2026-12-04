"""Bounded offline PL terrain optimization with conservative facet gradients."""
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, hstack, eye, vstack
from scipy.optimize import linprog


def gradient_matrix(xy, faces):
    xy=np.asarray(xy,float);faces=np.asarray(faces,int)
    if xy.ndim!=2 or xy.shape[1]!=2 or not len(xy)or not np.isfinite(xy).all() or faces.ndim!=2 or faces.shape[1]!=3 or not len(faces)or np.any(faces<0) or np.any(faces>=len(xy)):
        raise ValueError('Finite XY and valid triangular references required')
    q=xy[faces];m=q[:,1:]-q[:,0,None]
    determinant=np.linalg.det(m)
    scale=np.linalg.norm(m,axis=(1,2))**2
    if np.any(abs(determinant)<=1e-12*scale):raise ValueError('Projected degenerate/ill-conditioned construction facets require retriangulation')
    inv=np.linalg.inv(m);coef=np.concatenate((-inv.sum(2)[:,:,None],inv),axis=2)
    row=np.repeat(np.arange(len(faces)*2),3);col=np.repeat(faces[:,None,:],2,axis=1).reshape(-1)
    return coo_matrix((coef.reshape(-1),(row,col)),shape=(2*len(faces),len(xy))).tocsr()


def solve_facets(xy,faces,targets,fixed,lower=None,upper=None,maximum_grade=1.,directions=32,time_limit_seconds=30.,extra_linear=None):
    """Minimize L1 departure from design targets under hard per-facet bounds.

    Intersecting directional halfplanes at g*cos(pi/N) yields an INSCRIBED
    regular polygon within the L2 gradient disk. This loses at most1-cos(pi/N)
    of directional grade; infeasibility is not a proof of L2 infeasibility.
    """
    xy=np.asarray(xy,float);faces=np.asarray(faces,int);target=np.asarray(targets,float);n=len(xy)
    if target.shape!=(n,) or not np.isfinite(target).all():raise ValueError('Finite per-vertex fitting targets required')
    if not np.isfinite(maximum_grade)or maximum_grade<=0 or int(directions)!=directions or directions<8 or directions%2:
        raise ValueError('Positive grade and even directional count >=8 required')
    if not np.isfinite(time_limit_seconds)or time_limit_seconds<=0:raise ValueError('Finite positive solver time budget required')
    low=np.full(n,-np.inf)if lower is None else np.asarray(lower,float).copy()
    high=np.full(n,np.inf)if upper is None else np.asarray(upper,float).copy()
    if low.shape!=(n,)or high.shape!=(n,)or np.isnan(low).any()or np.isnan(high).any():raise ValueError('Valid per-vertex bounds required')
    for i,z in fixed.items():
        if int(i)!=i or i<0 or i>=n or not np.isfinite(z):raise ValueError('Invalid fixed control')
        low[i]=max(low[i],z);high[i]=min(high[i],z)
    if np.any(low>high):return None,{'status':'Infeasible fixed bounds','candidate_passed':False}
    g=gradient_matrix(xy,faces);angles=np.arange(directions)*2*np.pi/directions
    blocks=[np.cos(a)*g[0::2]+np.sin(a)*g[1::2]for a in angles]
    bound=maximum_grade*np.cos(np.pi/directions);a=vstack(blocks,format='csr');limits=np.full(a.shape[0],bound)
    if extra_linear is not None:
        extra,cap=extra_linear;extra=csr_matrix(extra);cap=np.asarray(cap,float)
        if extra.shape[1]!=n or cap.shape!=(extra.shape[0],)or not np.isfinite(extra.data).all()or not np.isfinite(cap).all():
            raise ValueError('Finite typed linear constraints with one column per terrain vertex required')
        a=vstack([a,extra],format='csr');limits=np.r_[limits,cap]
    # Fail before optimization if a fully fixed facet is already incompatible.
    fixedmask=low==high;fully=np.all(fixedmask[faces],axis=1)
    actual_fixed=[]
    if fully.any():
        z=np.where(fixedmask,low,0.);origin=float(np.median(z[fixedmask]));grad=(g@(z-origin)).reshape(-1,2)
        bad=np.flatnonzero(fully&(np.linalg.norm(grad,axis=1)>maximum_grade+1e-8))
        actual_fixed=[{'face':int(i),'gradient_norm':float(np.linalg.norm(grad[i]))}for i in bad]
    if actual_fixed:return None,{'status':'Actual L2-infeasible fully fixed facets','witnesses':actual_fixed,'candidate_passed':False}
    identity=eye(n,format='csr');zeros=coo_matrix((a.shape[0],n)).tocsr()
    matrix=vstack([hstack([a,zeros]),hstack([identity,-identity]),hstack([-identity,-identity])],format='csr')
    rhs=np.r_[limits,target,-target]
    # Translate elevations to avoid world-altitude-sized residual arithmetic.
    origin=float(np.median(target));rhs[:a.shape[0]]-=np.asarray(a@np.full(n,origin)).ravel()
    rhs[a.shape[0]:a.shape[0]+n]-=origin;rhs[a.shape[0]+n:]+=origin
    bounds=[(None if not np.isfinite(x)else x-origin,None if not np.isfinite(y)else y-origin)for x,y in zip(low,high)]+[(0,None)]*n
    result=linprog(np.r_[np.zeros(n),np.ones(n)],A_ub=matrix,b_ub=rhs,bounds=bounds,method='highs',
                   options={'time_limit':float(time_limit_seconds),'dual_feasibility_tolerance':1e-8,'primal_feasibility_tolerance':1e-8})
    report={'schema':'nsjt-constrained-facet-fit/1','status':result.message,'solver_status':int(result.status),
            'iterations':int(result.nit),'directions':int(directions),'conservative_gradient_inradius':float(bound),
            'maximum_allowed_gradient':float(maximum_grade),'restriction_fraction':float(1-np.cos(np.pi/directions)),
            'vertices':n,'facets':len(faces),'candidate_passed':False,'infeasibility_scope':'Conservative polyhedral PL problem only; not all possible L2 surfaces/topologies'}
    if not result.success or result.x is None:return None,report
    z=result.x[:n]+origin;grad=(g@(z-origin)).reshape(-1,2);norm=np.linalg.norm(grad,axis=1)
    residual=float(np.max(matrix@result.x-rhs,initial=0));bound_error=max(float(np.max(low-z,initial=0)),float(np.max(z-high,initial=0)))
    q=np.c_[xy,z][faces];normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);actual=np.linalg.norm(normal[:,:2],axis=1)/abs(normal[:,2])
    report.update(maximum_constraint_residual=residual,maximum_bound_residual_m=bound_error,
        maximum_actual_gradient=float(actual.max(initial=0)),maximum_actual_slope_degrees=float(np.degrees(np.arctan(actual.max(initial=0)))),
        gradient_vs_crossproduct_error=float(np.max(abs(actual-norm),initial=0)),objective_l1_m=float(np.sum(abs(z-target))),
        candidate_passed=bool(np.isfinite(z).all()and residual<=1e-7 and bound_error<=1e-7 and actual.max(initial=0)<=maximum_grade+1e-7))
    return (z if report['candidate_passed']else None),report
