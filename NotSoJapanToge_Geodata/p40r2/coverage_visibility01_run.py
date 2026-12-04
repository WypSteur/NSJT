from pathlib import Path
import sys,numpy as np,shapely,json
from shapely.geometry import shape,Point
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r_visibility import load,sha,jb,reconstructed_field,analyze
from p40r2_coverage import PatchField
D=Path(r'D:\NotSoJapanToge_Geodata');p=D/'p40r2/coverage01';base=D/'p40r/terrain_seed05';context=load(D/'p40/context01/context.json');frames=load(context['candidate_path'])['frames'];a=np.load(base/'regional_geometry.npz');b=np.load(p/'geometry.npz');source=np.load(context['boundary_npz'])['source_triangles'];deck=np.load(Path(context['candidate_path']).with_name('geometry.npz'));plane=np.load(D/'p40r/inputs01/source_planes.npz')['triangles'];domain=shape(load(p/'domain.geojson'));old=shape(load(base/'domain.geojson'));geo=load(context['protected_geojson']);coverage=shapely.union_all([old,domain,*shapely.polygons(plane[:,:,:2]),*[shape(f['geometry'])for f in geo['features']if f['properties']['role']in('source_ground','road_lane')]])
expected,dem,replay=reconstructed_field(context,frames,base,D/'p40r/seed05_code_receipt_during_build.json');field=PatchField(expected,np.load(p/'seam_authority.npz')['segments'],32.)
def hybrid(xy):
 values=expected(xy);keep=shapely.covers(domain,shapely.points(xy))
 if keep.any():values['z'][keep]=field(np.asarray(xy)[keep]);values['tolerance_m'][keep]=2.
 return values
try:
 r=analyze([('source_all_selected_LODs',source),('generated_regional',np.r_[a['vertices'][a['triangles']],b['vertices'][b['triangles']]]),('protected_road',deck['vertices'][deck['triangles']]),('protected_option_b_planes',plane)],frames,coverage,D/'p40r2/coverage_visibility01',expected_surface=hybrid,provenance={'inputs':{str(x):sha(x)for x in [p/'geometry.npz',p/'manifest.json',base/'regional_geometry.npz',D/'p40r/visibility_successor05/report.json']},'expected_mapping':replay,'new_owner_policy':'Only newcoveragepatchtargets use exactserializedseam-blendedreference; untouchedregional/sourceprojectionretainsoldmodel','historical_foundation_included':False})
 print(json.dumps({k:r[k]for k in('camera_count','ray_count','ground_probe_counts','visible_generated_underside_ray_hits','gate')}))
finally:dem.close()
