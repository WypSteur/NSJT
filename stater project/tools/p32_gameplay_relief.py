"""Coupled, generated-only gameplay relief and rigid stage layout proposals.

Frozen DEM/raw itineraries and v1 rejections are reference evidence. No game or
source writes. Horizontal bends are NOT secretly repaired by vertical scaling.
"""
from pathlib import Path
import argparse,hashlib,json,math
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.ndimage import gaussian_filter1d
from p32_placement import from_v1,point,direction,validate
from p32_routes import write_json,geometric_metrics

ROOT=Path(__file__).resolve().parents[1]
SCHEMA='nsjt-gameplay-relief-candidate-1'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def validate_config(c):
    if c['schema']!='nsjt-gameplay-relief-search-1' or c['accepted_level']!='not_so_japan_toge':raise ValueError('Wrong world/search schema')
    for key in ('target_lengths_m','valley_drop_choices_m','destination_climb_choices_m'):
        values=np.asarray(c[key],float)
        if not len(values) or not np.isfinite(values).all() or (values<=0).any():raise ValueError('Positive finite bounded choices required')
    bounds=np.asarray(c['stage_translation_z_bounds_m'],float)
    if bounds.shape!=(2,) or not np.isfinite(bounds).all() or bounds[0]>=bounds[1]:raise ValueError('Explicit finite stage-Z bounds required')
    if not math.isfinite(c['start_stage_translation_z_m']) or not bounds[0]<=c['start_stage_translation_z_m']<=bounds[1]:raise ValueError('Start gauge outside permitted search bounds')
    if not 0<c['dense_spacing_m']<=5:raise ValueError('Dense physical-chainage screening required')
    for profile in c['contexts'].values():
        if any(not math.isfinite(v) or v<=0 for v in profile.values()):raise ValueError('Finite positive context limits required')


def context_at(u,valley_center):
    u=np.asarray(u)
    return np.select([u<.08,u<valley_center-.08,u<=valley_center+.08,u<.88],
                     ['mountain_exit','foothill_descent','rural_valley','hilly_approach'],default='mountain_entry')


def profile(length,start_z,drop,rise,valley_center,start_grade,end_grade,spacing=2.):
    """Analytic C1 Hermite height profile in actual horizontal chainage metres.

    Interior knot one-sided second derivatives are checked explicitly. This is
    not claimed C2: derivative-two jumps remain a recorded transition limit.
    """
    if not .25<=valley_center<=.55 or length<=0 or min(drop,rise)<=0:raise ValueError('Invalid gameplay relief parameters')
    knots=np.array([0,valley_center-.08,valley_center+.08,1])*length
    valley=start_z-drop
    heights=np.array([start_z,valley+3,valley+3,valley+rise])
    slopes=np.array([start_grade,-.002,.002,end_grade])
    curve=CubicHermiteSpline(knots,heights,slopes)
    # Grade extrema solve z''=0. Vertical-curvature extrema solve
    # z'''*(1+z'^2)-3*z'*(z'')^2=0 on each cubic piece. Include both
    # one-sided context/knot limits, so a finite grid cannot hide a violation.
    from numpy.polynomial import Polynomial
    critical=[]
    for i,(left,right) in enumerate(zip(knots,knots[1:])):
        a,b,c,d=curve.c[:,i]
        g=Polynomial([c,2*b,3*a]);gp=g.deriv()
        numerator=gp.deriv()*(1+g*g)-3*g*gp*gp
        for poly in (g,gp,numerator):
            for root in poly.roots():
                if abs(root.imag)<1e-8 and 0<root.real<right-left:critical.append(left+float(root.real))
    boundaries=np.unique(np.r_[knots,.08*length,.88*length])
    s=np.unique(np.r_[np.arange(0,length,spacing),length,boundaries,critical,
                       np.clip(np.nextafter(boundaries,-np.inf),0,length),
                       np.clip(np.nextafter(boundaries,np.inf),0,length)])
    z=curve(s);g=curve(s,1);vk=np.abs(curve(s,2))/(1+g*g)**1.5
    return {'curve':curve,'s':s,'z':z,'grade':g,'vertical_curvature':vk,'knots':knots,'knot_heights':heights,'knot_slopes':slopes,
            'verification':'Analytic cubic critical points + both-sided context/knot limits + dense physical chainage samples'}


def vertical_screen(p,config,valley_center):
    contexts=context_at(p['s']/p['s'][-1],valley_center);details={};violations=[]
    length=p['s'][-1]
    edges=[0,.08*length,p['knots'][1],p['knots'][2],.88*length,length]
    names=['mountain_exit','foothill_descent','rural_valley','hilly_approach','mountain_entry']
    for name,left,right in zip(names,edges,edges[1:]):
        limits=config['contexts'][name];grades=[];curvatures=[]
        # Evaluate each cubic piece directly on its intersection with this
        # CLOSED context interval, including both one-sided knot limits. Do
        # not assign nextafter(s)/L through a rounded normalized coordinate.
        for i,(ka,kb) in enumerate(zip(p['knots'],p['knots'][1:])):
            lo,hi=max(left,ka),min(right,kb)
            if lo>hi:continue
            s=np.r_[lo,hi,p['s'][(p['s']>lo)&(p['s']<hi)]]-ka
            a,b,c,d=p['curve'].c[:,i]
            g=3*a*s*s+2*b*s+c;vk=np.abs(6*a*s+2*b)/(1+g*g)**1.5
            grades.append(float(np.abs(g).max()));curvatures.append(float(vk.max()))
        if not grades:raise ValueError('Missing required driving context')
        grade=max(grades);curvature=max(curvatures)
        ok=grade<=limits['max_abs_grade'] and curvature<=1/limits['min_vertical_radius_m']
        details[name]={'max_abs_grade':grade,'max_vertical_curvature_per_m':curvature,'limits':limits,'passed':ok,
                       'chainage_interval_m':[float(left),float(right)],'evaluation':'Per-piece critical points and closed interval limits; both knot sides'}
        if not ok:violations.append('context_vertical_'+name)
    minz=float(p['z'].min());prominence=min(p['z'][0]-minz,p['z'][-1]-minz)
    if prominence<config['minimum_valley_prominence_m']:violations.append('insufficient_valley_prominence')
    minimum_fraction=float(p['s'][np.argmin(p['z'])]/p['s'][-1])
    if not valley_center-.08<=minimum_fraction<=valley_center+.08:violations.append('valley_outside_rural_context')
    valley_mask=contexts=='rural_valley'
    if not (p['grade'][p['s']/p['s'][-1]<valley_center-.08].min()<-.005 and p['grade'][p['s']/p['s'][-1]>valley_center+.08].max()>.005):
        violations.append('missing_descent_or_ascent')
    return {'passed':not violations,'violations':violations,'contexts':details,
            'verification':p['verification'],
            'minimum_z_m':minz,'valley_minimum_chainage_fraction':minimum_fraction,'minimum_mountain_valley_prominence_m':float(prominence),
            'actual_valley_relief_range_m':float(np.ptp(p['z'][valley_mask])),
            'ascent_m':float(np.maximum(np.diff(p['z']),0).sum()),'descent_m':float(np.maximum(-np.diff(p['z']),0).sum()),
            'max_abs_grade':float(np.abs(p['grade']).max()),'max_vertical_curvature_per_m':float(p['vertical_curvature'].max()),
            'curvature_continuity':'C1 height; one-sided bounded vertical curvature; C2 transition refinement still required'}


def candidate(route,placements,ports,config,length,drop,rise):
    a,b=ports;source=from_v1(placements[a['stage_id']],config['start_stage_translation_z_m'])
    anchor=np.asarray(point(a['local']['position_m'],source))
    raw=np.asarray(route['local_xy_m'],float);ds=np.linalg.norm(np.diff(raw,axis=0),axis=1);keep=np.r_[True,ds>1e-8];raw=raw[keep]
    ref_s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(raw,axis=0),axis=1))]
    factor=length/ref_s[-1];scaled=(raw-raw[0])*factor+anchor[:2]
    terrain_z=np.asarray(route['sample_ground_elevation_m'],float)
    # Use geographic valley ORDER/relative context, never impose DEM absolute Z.
    valley_center=float(np.clip(np.argmin(gaussian_filter1d(terrain_z,20))/max(1,len(terrain_z)-1),.25,.55))
    ta=np.asarray(a['local']['outward_tangent_unit']);tb=np.asarray(b['local']['outward_tangent_unit'])
    start_grade=float(ta[2]/np.linalg.norm(ta[:2]));end_grade=float(-tb[2]/np.linalg.norm(tb[:2]))
    p=profile(length,anchor[2],drop,rise,valley_center,start_grade,end_grade,config['dense_spacing_m'])
    vertical=vertical_screen(p,config,valley_center)
    # Dense XY includes every original polyline corner: no shortening concealed
    # by resampling. This still does not make the cornered line an engineered road.
    ss=np.unique(np.r_[p['s'],ref_s*factor]);xy=np.column_stack([np.interp(ss,ref_s*factor,scaled[:,i]) for i in range(2)])
    # Algebraically identical grid/source chainages can differ by an ulp. They
    # must not create zero-length XY segments or bogus grade denominators.
    keep=np.r_[True,np.linalg.norm(np.diff(xy,axis=0),axis=1)>1e-9]
    ss,xy=ss[keep],xy[keep]
    z=p['curve'](ss);actual_distance=np.linalg.norm(np.diff(xy,axis=0),axis=1).sum()
    if abs(actual_distance-length)>1e-6:raise ValueError('Generated profile must use actual driving-chainage length')
    gmetric=geometric_metrics(xy,z)
    destination=from_v1(placements[b['stage_id']],float(z[-1]-b['local']['position_m'][2]))
    bp0=np.asarray(point(b['local']['position_m'],destination))
    destination['translation_xyz_m'][:2]=(np.asarray(destination['translation_xyz_m'][:2])+scaled[-1]-bp0[:2]).tolist();validate(destination)
    bpred=point(b['local']['position_m'],destination)
    bounds=config['stage_translation_z_bounds_m'];zbounded=all(bounds[0]<=t['translation_xyz_m'][2]<=bounds[1] for t in (source,destination))
    # Retain prior radius failures. XYZ relocation/height changes do not repair XY.
    horizontal={'passed':False,'status':'Rejected: compressed original cornered OSM alignment has not been replanned',
                'sampled_min_radius_m':gmetric['min_sampled_curve_radius_m'],
                'continuous_radius':'Undefined at original polyline corners; a smooth engineered XY alignment is required',
                'context_limits':{k:v['min_horizontal_radius_m'] for k,v in config['contexts'].items()}}
    ref_z=np.interp(ss/length,np.linspace(0,1,len(terrain_z)),terrain_z)
    adaptation=z-ref_z
    violations=[*vertical['violations'],'horizontal_alignment']
    if not zbounded:violations.append('stage_translation_Z_bounds')
    score=drop+rise # Declared relief prominence preference, subordinate to constraints.
    result={'schema':SCHEMA,'route_id':route['id'],'target_length_m':length,'actual_horizontal_chainage_m':float(actual_distance),
            'factor_generated_xy':float(factor),'source_stage_scale':1,'valley_drop_design_m':drop,'destination_climb_design_m':rise,
            'valley_center_fraction_from_reference_order':valley_center,'stage_placements':{a['stage_id']:source,b['stage_id']:destination},
            'stage_xyz_bounds_passed':zbounded,'source_local_geometry_unchanged':True,'source_relative_elevations_unchanged':True,
            'stage_Z_policy':'One uniform rigid offset per whole stage; no source mesh/terrain/forest deformation',
            'vertical':vertical,'horizontal':horizontal,'violations':violations,'full_geometry_passed':not violations,
            'endpoint_world_positions_m':[anchor.tolist(),bpred],
            'endpoint_grade_residuals':[float(p['curve'](0,1)-start_grade),float(p['curve'](length,1)-end_grade)],
            'endpoint_planar_position_residual_m':float(np.linalg.norm(np.asarray(bpred[:2])-scaled[-1])),
            'profile_parameters':{'knots_m':p['knots'].tolist(),'heights_m':p['knot_heights'].tolist(),'slopes_dz_ds':p['knot_slopes'].tolist()},
            'design_vs_DEM':{'policy':'Reference unchanged; generated heights follow explicit gameplay design, not geodetic equivalence',
                             'min_offset_m':float(adaptation.min()),'max_offset_m':float(adaptation.max()),
                             'height_RMS_difference_m':float(np.sqrt(np.mean(adaptation**2))),
                             'interpretation':'Design/reference difference, NOT surveyed earthworks quantity or a vertical datum correction'},
            'soft_relief_preference':float(score),'applied':False,'runtime_ready':False,
            'unknown':['Exact source bank/width/crown seam geometry','Endpoint XY tangent transition','Source stage/scenery/terrain/forest collision clearance',
                       'Native TerrainBlock yaw and omitted class defaults','C2 vertical transition refinement','Native contact/rendering/performance']}
    return result,{'s':ss,'xyz':np.column_stack([xy,z]),'reference_z':ref_z,'contexts':context_at(ss/length,valley_center)}


def search(config_path,output):
    c=load(config_path);validate_config(c);routes=load(ROOT/c['reference_routes']);matching=load(ROOT/c['geographic_stage_proposals']);catalog=load(ROOT/c['measured_ports'])
    placements={r['stage_id']:r['placement_proposal'] for r in matching['stages']};ports={p['id']:p for p in catalog['ports']};pair=[ports[c['source_port']],ports[c['destination_port']]]
    records=[];best={};preview_data={}
    for r in routes['routes']:
        for length in c['target_lengths_m']:
            for drop in c['valley_drop_choices_m']:
                for rise in c['destination_climb_choices_m']:
                    record,samples=candidate(r,placements,pair,c,length,drop,rise);records.append(record)
                    # Representative is a vertical-only choice; never full acceptance.
                    key=(not record['vertical']['passed'],not record['stage_xyz_bounds_passed'],-record['soft_relief_preference'],length,drop,rise)
                    if r['id'] not in best or key<best[r['id']][0]:best[r['id']]=(key,record);preview_data[r['id']]=samples
    report={'schema':'nsjt-gameplay-relief-search-result-1','config':c,'input_hashes':{str(p):sha(p) for p in [config_path,ROOT/c['reference_routes'],ROOT/c['geographic_stage_proposals'],ROOT/c['measured_ports']]},
            'candidates':records,'counts':{'evaluated':len(records),'vertical_profiles_passed':sum(r['vertical']['passed'] for r in records),
                                          'complete_geometries_passed':sum(r['full_geometry_passed'] for r in records)},
            'representative_vertical_only':[v[1] for k,v in sorted(best.items())],
            'previous_altitude_only_rejections':0,'historical_reclassification':'Every retained v1 candidate also failed horizontal curvature; none becomes wholly feasible merely by freeing rigid stageZ',
            'accepted_world_modified':False,'DEM_modified':False,'runnable_release':False}
    output=Path(output)
    if output.exists():raise ValueError('Fresh versioned relief output required')
    output.mkdir(parents=True);write_json(output/'search.json',report)
    for route_id,samples in preview_data.items():write_json(output/(route_id+'_vertical_only.json'),{'classification':'Generated-only design, horizontal route rejected; not a drivable connection',
        'xyz_m':samples['xyz'].tolist(),'chainage_m':samples['s'].tolist(),'reference_DEM_z_m':samples['reference_z'].tolist(),'context':samples['contexts'].tolist(),'runtime_ready':False})
    preview(best,preview_data,output)
    return report


def preview(best,data,output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(len(best),2,figsize=(13,10))
    for ax,(route_id,(_,record)) in zip(axes,sorted(best.items())):
        s=data[route_id];distance=s['s']/1000
        ax[0].plot(distance,s['reference_z'],color='.6',label='Reference GSI absolute ground')
        ax[0].plot(distance,s['xyz'][:,2],label='Generated gameplay relief')
        ax[0].set_title(route_id+' — vertical-only proposal');ax[0].set_ylabel('Separate reference/design heights (m)');ax[0].legend(fontsize=8)
        ax[1].plot(distance[:-1],np.diff(s['xyz'][:,2])/np.diff(s['s'])*100)
        ax[1].set_ylabel('Generated longitudinal grade (%)');ax[1].set_title('Actual horizontal chainage; XY curve failures retained')
        for a in ax:a.set_xlabel('Generated driving distance (km)');a.grid(alpha=.25)
    fig.suptitle('P3.2 gameplay-scale relief — rigid stage XYZ allowed; NO full-route acceptance')
    fig.tight_layout(rect=(0,.03,1,.96));fig.text(.02,.01,'Reference: GSI elevation / OSM roads. Colored design elevations are project-generated; no native session or source alteration.',fontsize=8)
    fig.savefig(output/'gameplay_relief.png',dpi=140);plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,default=ROOT/'configs/p32_gameplay_relief.json');p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=search(a.config,a.output);print(json.dumps({'counts':r['counts'],'output':str(a.output),'runtime_ready':False}))
