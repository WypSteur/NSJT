from pathlib import Path
import sys,unittest,io,json,numpy as np,shapely
from shapely.geometry import Polygon,box
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'tests'))
from p40_context import load,save,sha,DATA
from p40r2_surface import exact_boundary_snap
from p40r2_build import source_collision_overrides
from p40r2_pipeline import require_gates,package,GEOMETRY_GATES
D=DATA/'p40r2';out=D/'independent_root_tooling_review02';out.mkdir(exist_ok=False);snap=out/'source_snapshot';snap.mkdir()
names=['build','surface','refine','verify','pipeline','harmonic'];files=[ROOT/('tools/p40r2_'+n+'.py')for n in names]+[ROOT/('tests/test_p40r2_'+n+'.py')for n in names];before={str(p):sha(p)for p in files}
for p in files:(snap/p.name).write_bytes(p.read_bytes())
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName('test_p40r2_'+n)for n in names);stream=io.StringIO();test=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(out/'tests.txt').write_text(stream.getvalue(),encoding='utf-8');after={str(p):sha(p)for p in files}
# Explicit read-only behavioral cases for the new restricted snap mask.
v=np.array([[0,-1e-8,0],[1,-1e-8,0],[0,-1,0.]])
corrected,measure=exact_boundary_snap(v,[[0,2,1]],box(0,0,1,1),allowed_vertices=[True,False,False]);assert corrected[0,1]==0 and np.array_equal(corrected[1:],v[1:]);assert measure['vertices_moved']==1
try:exact_boundary_snap(v,[[0,2,1]],box(0,0,1,1),allowed_vertices=[True])
except ValueError:mask_length_rejected=True
else:mask_length_rejected=False
# Raw rejected diagnostic reports cannot be used as qualified geometry/package receipts.
rejected=D/'source_band01/report.json';neg=[]
for name,call,target in [('environment_geometry_review',lambda:require_gates(rejected,GEOMETRY_GATES,D/'source_band01/geometry.npz'),None),('standalone_package',lambda:package(out/'not_a_patch',rejected,out/'must_not_exist'),out/'must_not_exist')]:
 try:call()
 except (ValueError,FileNotFoundError)as e:neg.append({'operation':name,'rejected':True,'reason':str(e),'output_created':target.exists()if target else False})
 else:neg.append({'operation':name,'rejected':False})
old=np.load(D/'composition02/geometry.npz');band=np.load(D/'source_band01/geometry.npz');br=load(rejected);oldt=old['triangles'];newt=band['triangles'];newrole=band['roles'];oldrole=old['roles'];protected=np.unique(oldt[oldrole!=0]);selected=(oldrole==0)&(newrole==4)
def slopes(q):
 n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);return np.degrees(np.arccos(np.clip(abs(n[:,2])/np.linalg.norm(n,axis=1),0,1)))
before_slope=slopes(old['vertices'][oldt[selected]]);after_slope=slopes(band['vertices'][newt[selected]]);worsened=(after_slope>45.)&(after_slope>before_slope+1e-7)
band_review={'actual_geometry_sha256':sha(D/'source_band01/geometry.npz'),'construction_gate':br['construction_gate'],'triangles_unchanged':np.array_equal(oldt,newt),'XY_unchanged':np.array_equal(old['vertices'][:,:2],band['vertices'][:,:2]),'all_vertices_on_other_roles_fixed':np.array_equal(old['vertices'][protected],band['vertices'][protected]),'only_ordinary_band_roles_changed':bool(np.array_equal(newrole[~selected],oldrole[~selected])),'actual_band_facets':int(selected.sum()),'actual_new_slope_violations_over45_degrees':int(worsened.sum()),'reported_slope_count_matches':int(worsened.sum())==br['new_slope_violations'],'actual_maximum_generated_z_change_m':float(abs(band['vertices'][:,2]-old['vertices'][:,2]).max()),'fixed_control_conflicts':br['fixed_control_conflicts'],'discrete_solver_residual_m':br['maximum_discrete_weighted_mean_residual_m'],'verdict':'Rejected diagnostic remainsBlocked; small algebraic residual does not override slope/control/source-clearance failures'}
# Actual restricted numerical lane projection, keeping every nonordinary control.
snapdir=D/'numerical_lane_snap01';current=np.load(snapdir/'geometry.npz');sr=load(snapdir/'report.json');delta=np.linalg.norm(current['vertices'][:,:2]-old['vertices'][:,:2],axis=1);moved=delta>0;nonordinary=np.zeros(len(delta),bool);nonordinary[np.unique(oldt[oldrole!=0])]=True
ctx=load(DATA/'p40/context01/context.json');frames=load(ctx['candidate_path'])['frames'];cross=np.array([r['cross_section']for r in frames]);lane=Polygon(np.r_[cross[:,0,:2],cross[::-1,-1,:2]])
ordinary=np.flatnonzero(oldrole==0);polygons=shapely.polygons(current['vertices'][current['triangles'][ordinary],:2]);ids=shapely.STRtree(polygons).query(lane,predicate='intersects');intersections=shapely.intersection(polygons[ids],lane);areas=shapely.area(intersections);positive=intersections[areas>0];widths=[];witnesses=[]
for p in positive:
 for part in (list(p.geoms)if hasattr(p,'geoms')else[p]):
  if part.geom_type!='Polygon'or part.area<=0:continue
  rect=part.minimum_rotated_rectangle
  if rect.geom_type=='Polygon':
   xy=np.asarray(rect.exterior.coords);length=np.linalg.norm(np.diff(xy,axis=0),axis=1);width=float(length.min());widths.append(width)
   if len(witnesses)<12:witnesses.append({'area_m2':part.area,'minimum_rotated_rectangle_minor_span_m':width,'bounds_xy':part.bounds})
snap_review={'input_hash_matches_composition02':sr['input_sha256']==sha(D/'composition02/geometry.npz'),'actual_moved_vertices':int(moved.sum()),'actual_maximum_XY_displacement_m':float(delta.max()),'all_other_role_vertices_exact':np.array_equal(current['vertices'][nonordinary],old['vertices'][nonordinary]),'only_ordinary_only_vertices_move':bool(not np.any(moved&nonordinary)),'all_Z_unchanged':np.array_equal(current['vertices'][:,2],old['vertices'][:,2]),'triangles_roles_owners_parents_exact':all(np.array_equal(current[k],old[k])for k in('triangles','roles','owners','parent_triangle','input_triangle')),'actual_ordinary_lane_overlap_m2':float(areas.sum()),'positive_area_facet_pieces':len(positive),'maximum_minimum_rotated_rectangle_minor_span_m':max(widths,default=0),'residual_witnesses':witnesses,'interpretation':'Residual is explicitly nonzero. Minor span is a bounded double-precision polygon-strip measurement, not a native contact assertion or blanket tolerance for physical intrusions; complete road/source ownership gate remains separate.'}
report={'schema':'nsjt-p40r2-independent-root-code-review/2','reviewed_files':before,'files_unchanged_during_tests':before==after,'tests_run':test.testsRun,'tests_successful':test.wasSuccessful(),'new_behavioral_checks':{'allowed_mask_moves_only_selected_vertex':True,'bad_allowed_mask_length_rejected':mask_length_rejected,'farNone_mask_not_source_override':source_collision_overrides([{'triangle_range':[0,2],'collisionType':'None'},{'triangle_range':[2,4],'collisionType':'Visible Mesh Final'}],[False,False,True,False]).tolist()},'source_band_actual_review':band_review,'rejected_output_negatives':neg,'numerical_snap_actual_review':snap_review,'source_mask_contract_review':'Builder now qualifies only disabled eligible collision chunks; inherited far-None masks need no invented sourceclaim. Pipeline carries hash-bound typed collision ledger only when an actual override exists. Final builder validates precise eligible-face coverage and verification tags; independent actualfacet proofs still required.','packaging_review':'Code checks all10Passedgates, exactpatchmanifest, actualgeometry/environment/registry/scene/toolchain pins and generatedpayloadhashes; no qualified package execution performed.','verdict':'Bounded code/tests/protected-snap review Passed; rejected source_band01 and unresolvedphysical/worldgeometry gatesremainBlocked. No runtimecandidate, stagingorlaunch authorization.','input_artifacts':{str(p):sha(p)for p in(rejected,D/'source_band01/geometry.npz',D/'composition02/geometry.npz',snapdir/'geometry.npz',snapdir/'report.json')}}
save(out/'review.json',report);print(json.dumps({'tests':test.testsRun,'tests_passed':test.wasSuccessful(),'code_stable':before==after,'band':band_review,'snap':snap_review,'negative_rejections':neg}))
