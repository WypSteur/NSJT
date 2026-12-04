"""C2 generated relief on actual optimized XY chainage; original stages rigid."""
import numpy as np
from scipy.interpolate import BPoly,PPoly
from numpy.polynomial import Polynomial
from p32_gameplay_relief import profile as prior_design


def fit(length,start_z,drop,rise,valley_center,start_grade,end_grade,contexts):
    design=prior_design(length,start_z,drop,rise,valley_center,start_grade,end_grade)
    knots=design['knots'];heights=design['knot_heights'];slopes=design['knot_slopes']
    curve=PPoly.from_bernstein_basis(BPoly.from_derivatives(knots,[[z,g,0.] for z,g in zip(heights,slopes)]))
    bounds=[0,.08*length,knots[1],knots[2],.88*length,length]
    names=['mountain_exit','foothill_descent','rural_valley','hilly_approach','mountain_entry']
    piece=[];critical=[];continuity=[]
    for i,(lo,hi) in enumerate(zip(knots,knots[1:])):
        h=hi-lo;poly=Polynomial(curve.c[:,i][::-1]*h**np.arange(curve.c.shape[0]))
        g=poly.deriv()/h;acc=g.deriv()/h;jerk=acc.deriv()/h
        n=jerk*(1+g*g)-3*g*acc*acc
        roots=[]
        for p in (g,acc,n):roots.extend(float(r.real) for r in p.roots() if abs(r.imag)<1e-7 and 0<r.real<1)
        piece.append((poly,g,acc,np.asarray(roots)));critical.extend(lo+np.asarray(roots)*h)
        if i:
            previous=piece[i-1];ph=knots[i]-knots[i-1]
            continuity.append({'knot_m':float(lo),'position_jump_m':float(abs(previous[0](1)-poly(0))),
                'grade_jump':float(abs(previous[1](1)-g(0))),'second_derivative_jump_per_m':float(abs(previous[2](1)-acc(0)))})
    details={};violations=[]
    for name,left,right in zip(names,bounds,bounds[1:]):
        grades=[];curves=[]
        for i,(lo,hi) in enumerate(zip(knots,knots[1:])):
            a,b=max(lo,left),min(hi,right)
            if a>b:continue
            h=hi-lo;z,g,acc,roots=piece[i];aa,bb=(a-lo)/h,(b-lo)/h
            ts=np.r_[aa,bb,roots[(roots>aa)&(roots<bb)],np.linspace(aa,bb,17)]
            grades.extend(abs(g(ts)));curves.extend(abs(acc(ts))/(1+g(ts)**2)**1.5)
        maxg=float(max(grades));maxk=float(max(curves));limits=contexts[name]
        passed=maxg<=limits['max_abs_grade'] and maxk<=1/limits['min_vertical_radius_m']
        details[name]={'interval_m':[float(left),float(right)],'max_abs_grade':maxg,'max_vertical_curvature_per_m':maxk,'limits':limits,'passed':passed}
        if not passed:violations.append('vertical_'+name)
    s=np.unique(np.r_[np.arange(0,length,2),length,knots,critical]);z=curve(s)
    if max(v['second_derivative_jump_per_m'] for v in continuity)>1e-10:violations.append('internal_C2')
    return curve,{'schema':'nsjt-p33-c2-relief-1','passed':not violations,'violations':violations,'contexts':details,
        'knots_m':knots.tolist(),'knot_heights_m':heights.tolist(),'knot_grades':slopes.tolist(),'knot_second_derivatives_per_m':[0.]*len(knots),
        'coefficients':curve.c.tolist(),'internal_continuity':continuity,'minimum_z_m':float(z.min()),'maximum_z_m':float(z.max()),
        'ascent_m':float(np.maximum(np.diff(z),0).sum()),'descent_m':float(np.maximum(-np.diff(z),0).sum()),
        'max_abs_grade':max(d['max_abs_grade'] for d in details.values()),
        'max_vertical_curvature_per_m':max(d['max_vertical_curvature_per_m'] for d in details.values()),
        'source_continuity':'Original grade matched; original source second derivative not established by port measurement',
        'verification':'Normalized polynomial stationary roots and closed context/piece endpoints, with dense cross-checks'}
