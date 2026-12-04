"""Configuration-driven geographic component builder; no game/profile operations."""
from pathlib import Path
import argparse,hashlib,json,zipfile
import numpy as np
from p22_registry import fingerprint
from p32_sources import sha
from p32_geo_frame import GeoFrame
from p32_geodata import DemSampler
from p32_corridor import prototype,emit_partial,PROFILE

ROOT=Path(__file__).resolve().parents[1]


def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def build_keys(config,inputs):
    """Original library key is independent of proposed layout/road changes."""
    library=fingerprint({'package':config['accepted_package_sha256']})
    stage=fingerprint({'library':library,'stages':config['stages'],'proposals':inputs.get('stage_matching')})
    geographic=fingerprint({'dem':inputs['dem'],'landuse':inputs['landuse'],'roads':inputs['partial_route'],'frame':config['geographic_frame']})
    corridor=fingerprint({'geographic':geographic,'profile':config.get('road_profile',PROFILE),'seed':config['seed'],
                          'forest_type':config.get('forest_example_type'),'scenery_policy':config.get('scenery_species_claim')})
    attached=fingerprint({'stage_scene':stage,'corridor':corridor,'policy':config['source_policy']})
    return {'accepted_asset_library':library,'proposed_stage_scene':stage,'geographic_analysis':geographic,'generated_corridor':corridor,
            'stage_attached_connection_BLOCKED':attached}


def adapters(store,frame):
    import rasterio
    dem=DemSampler(Path(store)/'processed/dem_gsi_mercator.tif')
    land=rasterio.open(Path(store)/'processed/mlit_landuse_2021.tif')
    def height(xy):
        p=np.asarray(xy);lon,lat=frame.to_geographic(p[:,0],p[:,1]);return dem.sample(lon,lat)
    def landuse(xy):
        p=np.asarray(xy);lon,lat=frame.to_geographic(p[:,0],p[:,1])
        codes=[int(a[0]) for a in land.sample(zip(lon,lat),indexes=1)]
        return ['forest' if c==500 else 'agriculture' if c in (100,200) else 'water' if c==1100 else 'urban' if c==700 else 'unknown' if c==0 else 'other' for c in codes]
    return height,landuse,lambda:(dem.close(),land.close())


def verify_partial(output):
    import xml.etree.ElementTree as ET
    folder=Path(output);m=read(folder/'manifest.json');result=read(folder/'build_result.json')
    package=folder/'p32_geo_overlay.NOT_RUNTIME.zip'
    if sha(package)!=result['package_sha256'] or result['runtime_ready'] or m['runtime_ready']:
        raise ValueError('Partial package contract/hash mismatch')
    count=0
    with zipfile.ZipFile(package) as z:
        if len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!=set(m['files']):raise ValueError('Partial membership mismatch')
        for n,v in m['files'].items():
            b=z.read(n)
            if hashlib.sha256(b).hexdigest()!=v['sha256'] or len(b)!=v['bytes']:raise ValueError('Partial payload hash mismatch')
            if n.endswith('main.level.json'):raise ValueError('Partial assets must not become another playable map')
            if n.endswith('.dae'):
                tree=ET.fromstring(b);ids=[e.get('id') for e in tree.iter() if e.get('id')]
                if len(ids)!=len(set(ids)):raise ValueError('Generated XML duplicate identity')
                for e in tree.iter():
                    for attr in ('source','url','target'):
                        ref=e.get(attr,'')
                        if ref.startswith('#') and ref[1:] not in ids:raise ValueError('Generated XML unresolved reference')
                if not any(e.get('name','').endswith('_a300') for e in tree.iter()):raise ValueError('Positive LOD missing')
                count+=1
    return {'status':'Passed partial static package checks','mesh_files':count,'runtime_ready':False,'native_verified':False}


def build(config_path,store,output):
    config=read(config_path)
    if config['authored_level']!='not_so_japan_toge' or config['source_policy']['scale']!=1 or config['source_policy']['original_Z']!='immutable':
        raise ValueError('Single-world source preservation policy required')
    baseline=ROOT/'build/p31_lod_fix/release01'
    if sha(baseline/'not_so_japan_toge.zip')!=config['accepted_package_sha256']:raise ValueError('Accepted baseline changed')
    partial_path=ROOT/config['partial_route'];partial=read(partial_path)
    dem_path=Path(store)/'processed/dem_gsi_mercator.tif';land_path=Path(store)/'processed/mlit_landuse_2021.tif'
    inputs={'partial_route':sha(partial_path),'dem':sha(dem_path),'landuse':sha(land_path),'stage_matching':sha(ROOT/config['geographic_stage_proposals'])}
    if inputs['dem']!=partial['dem_sha256']:raise ValueError('Route DEM evidence changed')
    profile=dict(config.get('road_profile',PROFILE));keys=build_keys(config,inputs)
    output=Path(output)
    if output.exists():
        report=read(output/'report.json')
        if report['provenance']['build_key']!=keys['generated_corridor']:raise ValueError('Choose a fresh versioned output for changed inputs')
        return dict(verify_partial(output),incremental='Unchanged generated inputs; reused verified component without rewriting',build_keys=keys)
    frame=GeoFrame(*config['geographic_frame']['origin_lonlat'])
    if frame.metadata()!=partial['frame']:raise ValueError('Route coordinate-frame metadata differs')
    h,land,close=adapters(store,frame)
    try:
        artifact=prototype(partial['local_xyz_m'],h,profile,frame_id='p32_true_EN_at_139_36.48',
            provenance={'route_partial':str(partial_path),'source_route':partial['parent_route'],'sample_index_range':partial['sample_index_range'],
                        'dataset_hashes':inputs,'build_key':keys['generated_corridor'],'canonical_baseline_sha256':config['accepted_package_sha256'],
                        'vertical':'GSI observed elevation retained; no stage-Z calibration or vertical datum conversion'},
            landuse_sampler=land,forest_type=config['forest_example_type'],seed=config['seed'])
        if not artifact['report']['metrics']['feasible_sampled_alignment']:raise ValueError('Selected partial violates engineering profile')
        with zipfile.ZipFile(baseline/'not_so_japan_toge.zip') as z:
            member='levels/not_so_japan_toge/art/canonical/forest_type/'+config['forest_example_type'].removeprefix('NSJT_FOREST_TYPE_')+'.json'
            if member not in z.namelist():raise ValueError('Generated forest type missing from accepted canonical library')
        result=emit_partial(output,artifact,baseline/'registry.json')
        preview(artifact,partial['local_xyz_m'],output)
    finally:close()
    return dict(result,verification=verify_partial(output),build_keys=keys)


def preview(artifact,points,output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    p=np.asarray(points);g=artifact['geometry'];fig=plt.figure(figsize=(12,8))
    ax=fig.add_subplot(221,projection='3d')
    for role,color in [('terrain','#9d9b6f'),('road','#444444')]:
        v=g[role+'_vertices'];t=g[role+'_triangles'];ax.add_collection3d(Poly3DCollection(v[t],facecolor=color,edgecolor='none',alpha=.9))
    allv=np.concatenate([g['road_vertices'],g['terrain_vertices']]);mins=allv.min(axis=0);maxs=allv.max(axis=0)
    ax.set_xlim(mins[0],maxs[0]);ax.set_ylim(mins[1],maxs[1]);ax.set_zlim(mins[2]-5,maxs[2]+5)
    ax.set_box_aspect((maxs-mins)*[1,1,4]);ax.set_title('Actual generated road + DEM sides (Z exaggerated)')
    ax=fig.add_subplot(222);ax.plot(p[:,0],p[:,1]);ax.set_aspect('equal');ax.set_title('Rural component, true E/N local frame');ax.set_xlabel('East (m)');ax.set_ylabel('North (m)')
    dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
    ax=fig.add_subplot(223);ax.plot(dist,p[:,2]);ax.set_xlabel('Chainage (m)');ax.set_ylabel('GSI ground elevation (m)');ax.grid(alpha=.3)
    ax=fig.add_subplot(224);grade=np.diff(p[:,2])/np.diff(dist)*100;ax.plot(dist[1:],grade);ax.axhline(8,color='r',ls='--');ax.axhline(-8,color='r',ls='--');ax.set_xlabel('Chainage (m)');ax.set_ylabel('Sample grade %; declared bound +/-8');ax.grid(alpha=.3)
    fig.suptitle('P3.2 PARTIAL component: not joined to original stages, not runtime accepted')
    fig.text(.01,.008,'Sources: GSI elevation; MLIT land-use2021; OpenStreetMap contributors (ODbL). Geometry design is generated.',fontsize=8)
    fig.tight_layout(rect=(0,.025,1,.96));fig.savefig(Path(output)/'prototype_diagnostic.png',dpi=150);plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['build','verify','audit','normalize'])
    p.add_argument('--config',type=Path,default=ROOT/'configs/p32_world.json')
    p.add_argument('--store',type=Path,default=Path(r'D:\NotSoJapanToge_Geodata\p32'))
    p.add_argument('--output',type=Path,default=Path(r'D:\NotSoJapanToge_Geodata\p32\build\partial01'))
    a=p.parse_args()
    if a.command=='build':r=build(a.config,a.store,a.output)
    elif a.command=='verify':r=verify_partial(a.output)
    else:
        import p32_geodata as data
        r=data.audit(a.store) if a.command=='audit' else {'dem':data.normalize_dem(a.store),'mlit':data.normalize_mlit(a.store),'osm':data.normalize_osm(a.store)}
    print(json.dumps(r))


if __name__=='__main__':main()
