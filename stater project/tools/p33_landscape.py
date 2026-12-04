"""Generated-only, route-relative DEM side corridor for a P3.3 road candidate.

Variable-width source cross sections define the lane exclusion. Every actual
DEM query and generated elevation departure is retained. A route-relative warp
is explicitly different from sampling terrain at the same game-world XY.
No native package, source-stage blending claim, support floor or tree placement.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
from p30_backend import dae_mesh
from p32_geo_frame import GeoFrame
from p32_geodata import DemSampler

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(r'D:\NotSoJapanToge_Geodata\p32')
PROFILE = {'schema': 'nsjt-p33-generated-landscape-profile/1',
           'frame_stride': 10, 'lateral_offsets_from_road_edge_m': [.25, 1.5, 5., 15., 30.],
           'shoulder_below_edge_m': .12, 'shoulder_adaptation_distance_m': 15.,
           'reference_cross_relief_factor': .35, 'max_generated_lateral_slope': .65,
           'classification': 'Declared provisional generated design; not measured source terrain or legal engineering limits'}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def station_correspondence(frames, reference_xy, stride):
    """Same normalized itinerary order, not literal geographic point identity."""
    if isinstance(stride, bool) or not isinstance(stride, int) or stride < 1:
        raise ValueError('Positive integer frame stride required')
    station = np.array([f['distance_m'] for f in frames], float)
    ref = np.asarray(reference_xy, float)
    if len(station) < 2 or not np.isfinite(station).all() or np.any(np.diff(station) <= 0):
        raise ValueError('Strictly increasing finite physical chainage required')
    if ref.ndim != 2 or ref.shape[1] != 2 or not np.isfinite(ref).all():
        raise ValueError('Finite metric reference itinerary required')
    keep = np.r_[True, np.linalg.norm(np.diff(ref, axis=0), axis=1) > 1e-8]
    ref = ref[keep]
    if len(ref) < 2:
        raise ValueError('Degenerate geographic reference')
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ref, axis=0), axis=1))]
    indices = np.unique(np.r_[np.arange(0, len(frames), stride), len(frames)-1])
    u = station[indices] / station[-1]
    center = np.column_stack([np.interp(u * distance[-1], distance, ref[:, i]) for i in range(2)])
    # The reference tangent is deliberately generalized at the output interval,
    # never treated as a centimetre-accurate source-road edge.
    tangent = np.gradient(center, axis=0)
    lengths = np.linalg.norm(tangent, axis=1)
    if np.any(lengths <= 1e-8):
        raise ValueError('Ambiguous reference travel direction')
    tangent /= lengths[:, None]
    left = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    return indices, station[indices], center, left, float(distance[-1])


def finite_heights(sampler, xy, *, required):
    heights = np.asarray(sampler(np.asarray(xy, float)), float)
    if heights.shape != (len(xy),):
        raise ValueError('DEM sampler must return one height per actual query')
    if required and not np.isfinite(heights).all():
        raise ValueError('Required reference DEM has a coverage gap; do not replace NoData with zero')
    return heights


def side_offsets(station, side, offsets, adaptations):
    """Continuous generated footprint narrowing, never removal of source faces.

    A contact-based footprint design is not a measured source-boundary blend.
    Full source intersection verification remains mandatory after any change.
    """
    result=np.broadcast_to(np.asarray(offsets,float),(len(station),len(offsets))).copy()
    factor=np.ones(len(station))
    for row in adaptations:
        if row['side'] not in (-1,1) or not row.get('source_contact_evidence'):
            raise ValueError('Source-qualified measured footprint adaptation required')
        lo,hi=row['plateau_interval_m'];taper=row['taper_distance_m'];outer=row['outer_extent_from_road_edge_m']
        if not np.isfinite([lo,hi,taper,outer]).all() or lo>hi or taper<=0 or not offsets[0]<outer<offsets[-1]:
            raise ValueError('Invalid bounded footprint adaptation')
        if row['side']!=side:continue
        distance=np.maximum(lo-station,np.maximum(station-hi,0))
        t=np.clip(distance/taper,0,1);smooth=t*t*t*(10+t*(-15+6*t))
        target=(outer-offsets[0])/(offsets[-1]-offsets[0])
        factor=np.minimum(factor,target+(1-target)*smooth)
    return offsets[0]+(result-offsets[0])*factor[:,None]


def generate(candidate, reference_xy, dem_sampler, landuse_sampler, *, profile=None):
    p = dict(PROFILE if profile is None else profile)
    if candidate.get('planning_geometry_passed') is not True or candidate.get('surface', {}).get('passed') is not True:
        raise ValueError('Actual complete road geometry must pass before landscape design')
    offsets = np.array(p['lateral_offsets_from_road_edge_m'], float)
    attach=p.get('attach_to_generated_road_top_edge',False)
    if len(offsets) < 2 or not np.isfinite(offsets).all() or offsets[0] < 0 or np.any(np.diff(offsets) <= 0) or (offsets[0]==0 and attach is not True):
        raise ValueError('Ordered positive side-only offsets required')
    if attach and (offsets[0]!=0 or not np.isfinite(p.get('shoulder_fall_distance_m',np.nan)) or p['shoulder_fall_distance_m']<=0):
        raise ValueError('Exact top-edge attachment requires explicit zero offset and finite shoulder fall distance')
    for key in ('shoulder_below_edge_m', 'shoulder_adaptation_distance_m',
                'reference_cross_relief_factor', 'max_generated_lateral_slope'):
        if not np.isfinite(p[key]) or p[key] <= 0:
            raise ValueError('Finite positive generated terrain profile required')
    frames = candidate['frames']
    full_sec = [np.asarray(f['cross_section'], float) for f in frames]
    lane = Polygon(np.concatenate(([s[0, :2] for s in full_sec], [s[-1, :2] for s in full_sec[::-1]])))
    if not lane.is_valid or lane.area <= 0:
        raise ValueError('Actual variable-width lane footprint invalid')
    idx, station, ref, ref_left, ref_length = station_correspondence(frames, reference_xy, p['frame_stride'])
    sections = [full_sec[i] for i in idx]
    left = np.array([s[0, :2] for s in sections]);right = np.array([s[-1, :2] for s in sections])
    lateral = left - right
    width = np.linalg.norm(lateral, axis=1)
    if np.any(width <= 0) or not np.isfinite(width).all():
        raise ValueError('Actual source-aware cross section width missing')
    lateral /= width[:, None]
    road_center = np.array([frames[i]['position'] for i in idx])
    ref_center_z = finite_heights(dem_sampler, ref, required=True)
    vertices=[];faces=[];ledger=[];query_ledger=[];vertex_classes=[]
    for i, q in enumerate(ref):
        query_ledger.append({'query_id': 'reference_center_' + str(i), 'kind': 'route_reference_center',
                             'query_local_xy_m': q.tolist(), 'GSI_ground_height_m': float(ref_center_z[i])})
    for side, edge in [(1, 0), (-1, -1)]:
        local_offsets=side_offsets(station,side,offsets,p.get('lateral_extent_adaptations',[]))
        edge_xyz = np.array([s[edge] for s in sections])
        game_xy = edge_xyz[:, None, :2] + side*lateral[:, None, :]*local_offsets[:,:,None]
        ref_xy = ref[:, None, :] + side*ref_left[:, None, :]*(width[:, None, None]/2 + local_offsets[:,:,None])
        reference_h = finite_heights(dem_sampler, ref_xy.reshape(-1, 2), required=True).reshape(game_xy.shape[:2])
        literal_h = finite_heights(dem_sampler, game_xy.reshape(-1, 2), required=False).reshape(game_xy.shape[:2])
        if landuse_sampler is None:
            codes = np.zeros(game_xy.shape[:2], int)
        else:
            codes = np.asarray(landuse_sampler(ref_xy.reshape(-1, 2)))
            if codes.shape != (game_xy.shape[0]*game_xy.shape[1],):
                raise ValueError('Land-use query shape differs')
            codes = codes.reshape(game_xy.shape[:2]).astype(int)
        distance = local_offsets
        relative = (reference_h-ref_center_z[:, None])*p['reference_cross_relief_factor']
        bound = (width[:, None]/2+distance)*p['max_generated_lateral_slope']
        clipped = np.clip(relative, -bound, bound)
        outer_design = road_center[:, 2, None]+clipped
        t = np.clip(distance/p['shoulder_adaptation_distance_m'], 0, 1)
        weight = t*t*t*(10+t*(-15+6*t))
        if attach:
            fall=np.clip(distance/p['shoulder_fall_distance_m'],0,1)
            fall=fall*fall*fall*(10+fall*(-15+6*fall))
            inner_target=edge_xyz[:,2,None]-p['shoulder_below_edge_m']*fall
        else:
            inner_target = edge_xyz[:, 2, None]-p['shoulder_below_edge_m']
        z = inner_target*(1-weight)+outer_design*weight
        grid = np.concatenate((game_xy, z[:, :, None]), axis=2)
        base = len(vertices);vertices.extend(grid.reshape(-1,3));vertex_classes.extend(codes.ravel())
        for i in range(len(station)):
            for j in range(len(offsets)):
                number = base+i*len(offsets)+j
                literal = float(literal_h[i,j]) if np.isfinite(literal_h[i,j]) else None
                rqid=f'reference_side_{side}_{i}_{j}';gqid=f'literal_world_{side}_{i}_{j}'
                query_ledger.extend([
                    {'query_id':rqid,'kind':'warped_itinerary_reference','query_local_xy_m':ref_xy[i,j].tolist(),'GSI_ground_height_m':float(reference_h[i,j])},
                    {'query_id':gqid,'kind':'literal_game_world_XY_geographic_reference','query_local_xy_m':game_xy[i,j].tolist(),'GSI_ground_height_m':literal}])
                ledger.append({'vertex':number,'source_road_frame_index':int(idx[i]),'chainage_m':float(station[i]),
                               'side':side,'offset_from_actual_road_edge_m':float(local_offsets[i,j]),
                               'actual_outer_side_band_extent_m':float(local_offsets[i,-1]),
                               'actual_road_width_xy_m':float(width[i]),'world_xyz_m':grid[i,j].tolist(),
                               'reference_query_id':rqid,'literal_world_XY_query_id':gqid,
                               'reference_center_query_id':'reference_center_'+str(i),
                               'generated_Z_minus_warped_reference_DEM_m':float(z[i,j]-reference_h[i,j]),
                               'generated_Z_minus_literal_XY_DEM_m':None if literal is None else float(z[i,j]-literal),
                               'generated_relative_relief_cap_applied':bool(relative[i,j]!=clipped[i,j]),
                               'reference_landuse_code':int(codes[i,j]),
                               'reference_mapping':'Normalized itinerary order + unscaled lateral metres, not same-world-XY elevation'})
        cols=len(offsets)
        for i in range(len(station)-1):
            for j in range(cols-1):
                a=base+i*cols+j;b=a+cols
                for face in [(a,b,a+1),(a+1,b,b+1)]:
                    face=list(face);v=np.asarray([vertices[n] for n in face])
                    normal=np.cross(v[1]-v[0],v[2]-v[0])
                    if abs(normal[2])<1e-9:
                        raise ValueError('Degenerate terrain triangle')
                    if normal[2]<0:face.reverse()
                    if Polygon(v[:,:2]).intersection(lane).area>1e-7:
                        raise ValueError('Side terrain crosses actual variable-width lane; no hidden support floor')
                    faces.append(face)
    v=np.asarray(vertices);f=np.asarray(faces,int)
    delta=np.array([x['generated_Z_minus_warped_reference_DEM_m'] for x in ledger])
    report={'schema':'nsjt-p33-landscape-plan/2','candidate':candidate['id'],'runtime_ready':False,
            'classification':'Provisional generated-only side corridor, not source terrain blend/native support acceptance',
            'profile':p,'vertices':len(v),'triangles':len(f),'source_road_frames':len(frames),
            'terrain_chainage_rows':len(station),'road_width_range_m':[float(width.min()),float(width.max())],
            'lane_exclusion':'Verified every generated triangle outside exact full-frame variable-width road footprint',
            'min_lateral_setback_m':float(offsets[0]),
            'gap_policy':('Exact generated road TOPedge shared at every physical road frame; generated shoulderfall below edge; no source-stage blend claim'
                          if attach else 'Visible quarter-metre unjoined edge; no seamless shoulder/source blend claim'),
            'reference_itinerary_length_m':ref_length,'game_road_length_m':float(station[-1]),
            'height_policy':'Generated road-relative relief plus35percent of corresponding reference lateral DEM relief, capped by declared side-slope profile; not earthwork quantities',
            'all_DEM_queries_recorded':len(query_ledger),'modified_original_DEM':False,
            'modified_source_stage_geometry_or_terrain':False,'new_forest_placements':0,
            'generated_Z_minus_warped_reference_DEM_m':{'min':float(delta.min()),'max':float(delta.max())},
            'generated_relief_cap_vertices':sum(x['generated_relative_relief_cap_applied'] for x in ledger),
            'landuse_policy':'Actual MLIT2021 nominal100m reference zoning; not surveyed field boundaries or observed tree positions',
            'landuse_vertex_counts':{str(int(c)):int(np.sum(np.asarray(vertex_classes)==c)) for c in np.unique(vertex_classes)},
            'source_clearance':'Pending actual side-corridor intersection assessment; no exemption for terrain',
            'protected_stage_boundary_blend':'Unknown; no original boundary surface measurements used to blend these side meshes',
            'watercourse_clearance':'Unknown; reference bridge tags are not channel footprints',
            'native_terrain_yaw_and_contact':'Unknown; no launch/staging',
            'blockers':['side_corridor_source_clearance_pending','protected_stage_boundary_blend_unverified','watercourse_clearance_unverified','native_stage_transform_contracts_unverified']}
    return {'vertices':v,'triangles':f,'reference':ref,'station':station,'query_ledger':query_ledger,
            'vertex_ledger':ledger,'report':report}


def build(candidate_dir,output,*,store=STORE,routes_path=ROOT/'reports/p32_routes01/final02/real_routes.json',profile=None):
    candidate_dir=Path(candidate_dir);output=Path(output)
    if output.exists():raise ValueError('Fresh versioned output required; historical products are immutable')
    candidate_path=candidate_dir/'candidate.json';candidate=read(candidate_path);routes=read(routes_path)
    route=next(r for r in routes['routes'] if r['id']==candidate['reference_route'])
    dem_path=Path(store)/'processed/dem_gsi_mercator.tif';land_path=Path(store)/'processed/mlit_landuse_2021.tif'
    if sha(dem_path)!=routes['dem_sha256'] or sha(land_path)!=routes['landuse_sha256']:
        raise ValueError('Frozen geographic dataset differs')
    import rasterio
    frame=GeoFrame(*routes['frame']['origin_lonlat']);dem=DemSampler(dem_path);land=rasterio.open(land_path)
    def h(q):
        lon,lat=frame.to_geographic(q[:,0],q[:,1]);return dem.sample(lon,lat)
    def l(q):
        lon,lat=frame.to_geographic(q[:,0],q[:,1]);return np.array([row[0] for row in land.sample(zip(lon,lat),indexes=1)])
    try:artifact=generate(candidate,route['local_xy_m'],h,l,profile=profile)
    finally:dem.close();land.close()
    artifact['report']['provenance']={'generator_file':str(Path(__file__).resolve()),'generator_sha256':sha(__file__),
        'profile_sha256':hashlib.sha256(json_bytes(artifact['report']['profile'])).hexdigest(),
        'candidate_file':str(candidate_path),'candidate_sha256':sha(candidate_path),
        'route_reference_file':str(routes_path),'route_reference_sha256':sha(routes_path),
        'dem':{'file':str(dem_path),'sha256':routes['dem_sha256'],'method':'Nearest native GSI raster pixel; ground not pavement'},
        'landuse':{'file':str(land_path),'sha256':routes['landuse_sha256']},'frame':frame.metadata()}
    output.mkdir(parents=True)
    np.savez_compressed(output/'terrain_geometry.npz',vertices=artifact['vertices'],triangles=artifact['triangles'])
    (output/'terrain_plan.json').write_bytes(json_bytes(artifact['report']))
    (output/'DEM_queries.json').write_bytes(json_bytes(artifact['query_ledger']))
    (output/'terrain_vertex_provenance.json').write_bytes(json_bytes(artifact['vertex_ledger']))
    (output/'placements.json').write_bytes(json_bytes(candidate['placements']))
    origin=artifact['vertices'][0].copy()
    (output/'terrain_PROVISIONAL.dae').write_bytes(dae_mesh(artifact['vertices']-origin,artifact['triangles'],
        'NSJT_P33_PROVISIONAL_EARTH','p33_landscape_provisional'))
    (output/'asset_origin.json').write_bytes(json_bytes({'origin_world_m':origin.tolist(),'native_package':False,'no_new_level':True}))
    # No scene patch, material registration, vegetation or playable ZIP.
    return artifact


def preview(artifact,output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    v=artifact['vertices'];ledger=artifact['vertex_ledger'];station=artifact['station']
    fig,ax=plt.subplots(2,2,figsize=(13,9))
    ax[0,0].scatter(v[:,0],v[:,1],c=v[:,2],s=2,cmap='terrain');ax[0,0].axis('equal');ax[0,0].set_title('Actual side-only terrain vertices, game world')
    ax[0,1].plot(artifact['reference'][:,0],artifact['reference'][:,1]);ax[0,1].axis('equal');ax[0,1].set_title('Different real itinerary reference XY')
    n=len(station);cols=len(artifact['report']['profile']['lateral_offsets_from_road_edge_m'])
    for side,label in [(0,'left'),(1,'right')]:
        ids=np.arange(side*n*cols,(side+1)*n*cols,cols)
        ax[1,0].plot(station,v[ids,2],label=label+' generated near shoulder')
        raw=np.array([ledger[i]['generated_Z_minus_warped_reference_DEM_m'] for i in ids])
        ax[1,1].plot(station,raw,label=label)
    ax[1,0].set_ylabel('Generated Z (m)');ax[1,0].legend();ax[1,1].set_ylabel('Generated Z minus route-reference DEM (m)');ax[1,1].legend()
    for a in ax[1]:a.set_xlabel('Actual road chainage (m)');a.grid(alpha=.3)
    fig.suptitle('P3.3 PROVISIONAL terrain design: no source blend / native contact acceptance')
    fig.text(.01,.005,'GSI DEM + MLIT2021 reference zoning; generated elevations are design data. No new trees.',fontsize=9)
    fig.tight_layout(rect=(0,.02,1,.96));fig.savefig(Path(output)/'terrain_diagnostic.png',dpi=140);plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--profile',type=Path);args=p.parse_args()
    artifact=build(args.candidate,args.output,profile=None if args.profile is None else read(args.profile));preview(artifact,args.output)
    print(json.dumps(artifact['report'],sort_keys=True))


if __name__=='__main__':main()
