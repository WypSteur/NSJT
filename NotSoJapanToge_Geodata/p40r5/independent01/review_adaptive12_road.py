import sys,json,time,hashlib
from pathlib import Path
import numpy as np,shapely
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r2_scenery import SourceCache
from p40r4_infrastructure import retained_road_index
D=Path('D:/NotSoJapanToge_Geodata');a=np.load(D/'p40r5/adaptive12/geometry.npz');mask=a['input_triangle']<0;ids=np.flatnonzero(mask);soil=a['vertices'][a['triangles'][mask]];cache=SourceCache();road,meta=retained_road_index(cache);cache.close();s=shapely.polygons(soil[:,:,:2]);rp=shapely.polygons(road.tri[:,:,:2]);pair=shapely.STRtree(rp).query(s,predicate='intersects');overlap=shapely.intersection(s[pair[0]],rp[pair[1]]);area=shapely.area(overlap);valid=area>1e-12;hits=[];maxdz=-np.inf;maxrow=None
for i,j,p,ar in zip(pair[0,valid],pair[1,valid],overlap[valid],area[valid]):
 xy=shapely.get_coordinates(p);q=soil[i];r=road.tri[j];n=np.cross(q[1]-q[0],q[2]-q[0]);m=np.cross(r[1]-r[0],r[2]-r[0]);z=q[0,2]-(xy-q[0,:2])@n[:2]/n[2];w=r[0,2]-(xy-r[0,:2])@m[:2]/m[2];dz=z-w
 row={'generated_face':int(ids[i]),'road_face':int(j),'area_m2':float(ar),'minimum_soil_minus_road_m':float(dz.min()),'maximum_soil_minus_road_m':float(dz.max())}
 if dz.max()>maxdz:maxdz=float(dz.max());maxrow=row
 if dz.min()<3 and dz.max()>-.05:hits.append(row)
r={'geometry_sha256':hashlib.sha256((D/'p40r5/adaptive12/geometry.npz').read_bytes()).hexdigest(),'actual_road_manifest':meta,'new_generated_facets':len(soil),'positive_area_projected_pairs':int(valid.sum()),'declared_prism_height_m':3.,'declared_below_road_screen_m':.05,'prism_hits':hits,'maximum_soil_minus_road_m':maxdz if np.isfinite(maxdz)else None,'maximum_witness':maxrow,'limitations':'Finite positive-area facet/road PL overlap. This is geometry, not native wheel-contact acceptance.'};(D/'p40r5/independent01/adaptive12_road_prism.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k not in ('prism_hits','actual_road_manifest')},indent=2));print('ROADFACETS',len(road.tri),'PRISMHITS',len(hits),hits[:5])

