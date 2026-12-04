"""Recompile scene-only recovery overlay from original records; never stage.

No full integrated runtime release is claimed while Forest JSON ordering lacks
native evidence. Reuses all accepted mesh/material/texture/road payloads by hash.
"""
import argparse
import collections
import copy
import hashlib
import json
from pathlib import Path
import zipfile
import numpy as np
from shapely.geometry import Polygon

import p35_world as frozen
import p35_planar as planar
import p35r_native as native
import p35r_verify as independent
from p30_backend import json_bytes

FAILED = frozen.DATA / 'p35i/release01'
FAILED_SHA = '978115181dff3dc3ce8587fab612113d4641341f30e19b1028a6dc1c8e1b9660'
OUT = frozen.DATA / 'p35r/scene02'


def digest(raw): return hashlib.sha256(raw).hexdigest()


def planar_correction(package, stages, placements, sources, rows):
    patches = {}; verification = {}; probes = []
    for stage in ('akina', 'akagi'):
        spec = stages[stage]; old = rows[spec['scene']['name']]
        source = next(x for x in sources[stage].values() if x['class'] == 'TerrainBlock')
        member = old['shapeName'].lstrip('/'); raw = package.read(member)
        # Existing strict decoder still checks exact attributes/topology/references.
        # Source rounded basis was already baked into these immutable vertices.
        material = spec['material_mapping']['candidate_definition']['name']
        import xml.etree.ElementTree as ET
        root = ET.fromstring(raw); ns = {'c': planar.NS}
        geometry_id = root.find('./c:library_geometries/c:geometry', ns).get('id')
        name = geometry_id.removesuffix('-mesh')
        v, normals = planar.decode(raw, name, material)
        row = copy.deepcopy(old)
        row['position'] = native.transform_position(source['position'], placements[stage])
        row['rotationMatrix'] = native.encode_scene_basis(native.yaw_basis(placements[stage]))
        # Source extent evidence: 256*14m. No manufactured relief or thick slab.
        span = spec['footprint_resolution']['nominal_span_m']
        original_local = np.array([[0, 0, 0], [span, 0, 0], [span, span, 0], [0, span, 0.]])
        source_chunks = np.array(source['rotationMatrix']).reshape(3, 3)
        if not np.array_equal(v, original_local @ source_chunks):
            raise ValueError('Original approved planar source basis/vertices changed')
        expected = independent.geometry(original_local, source['rotationMatrix'], source['position'], [1,1,1], placements[stage])
        # Decode effective output directly, independently of compiler encode.
        actual = v @ np.array(row['rotationMatrix']).reshape(3, 3) + row['position']
        error = float(np.max(np.linalg.norm(actual-expected, axis=1)))
        if error > 1e-9: raise ValueError('Corrected finite corners not source-equivalent')
        failed = v @ np.array(old['rotationMatrix']).reshape(3, 3) + old['position']
        normal = np.cross(actual[1]-actual[0], actual[3]-actual[0]); normal /= np.linalg.norm(normal)
        if normal[2] <= 0 or not np.allclose(normals, [0,0,1], atol=1e-14): raise ValueError('Planar normal changed')
        if any(row[k] != old[k] for k in old if k not in ('position', 'rotationMatrix')): raise ValueError('Nontransform planar field changed')
        poly = Polygon(expected[:, :2]); center = expected.mean(0); edge = (expected[0]+expected[1])/2
        outward = edge-center; outward /= np.linalg.norm(outward)
        unrotated = original_local @ source_chunks + source['position'] + placements[stage]['translation_xyz_m']
        unrotated_poly = Polygon(unrotated[:, :2])
        points = [('inside', center, True), ('edge_inside', edge-outward*2, True), ('outside', edge+outward*2, False)]
        for label, area, hit in [('rotated_only', poly.difference(unrotated_poly), True),
                                 ('unrotated_only', unrotated_poly.difference(poly), False)]:
            p = area.representative_point(); points.append((label, np.array([p.x,p.y,center[2]]), hit))
        for label, p, hit in points:
            probes.append({'id': stage+'_'+label, 'target': row['name'], 'start_m': (p+[0,0,5]).tolist(),
                           'length_m': 10, 'expected_hit': hit, 'height_m': float(p[2])})
        patches[row['name']] = row
        verification[stage] = {'status': 'Verified offline; native contact Unknown', 'shape_sha256': digest(raw),
            'corrected_scene': row, 'corners_world_m': expected.tolist(), 'normal_world': normal.tolist(),
            'nominal_span_m': span, 'max_corrected_corner_error_m': error,
            'max_failed_corner_displacement_m': float(np.max(np.linalg.norm(failed-expected, axis=1))),
            'plane_z_m': float(expected[0,2]), 'two_triangle_geometry_unchanged': True,
            'material_definition_unchanged': True, 'collision_contact': 'Unknown', 'open_surface': True}
    probes += [{'id':'independent_positive_control','target':'p35i_positive_control','start_m':[10000,-10000,105],
                'length_m':10,'expected_hit':True,'height_m':100},
               {'id':'independent_negative_control','start_m':[10010,-10000,105],'length_m':10,'expected_hit':False}]
    return patches, verification, probes


def prepare():
    failed_zip = FAILED/'not_so_japan_toge.zip'
    if frozen.sha(failed_zip) != FAILED_SHA: raise ValueError('Frozen failed package changed')
    frozen.check_pins(frozen.INPUT_PINS)
    frozen.check_pins({frozen.SOURCE/(label+'.zip'): frozen.SOURCE_PINS[s] for s,label in frozen.SOURCES.items()})
    placements = frozen.load(frozen.CANDIDATE/'placements.json'); evidence = frozen.defaults()
    ledger = frozen.load(FAILED/'source_disposition.json'); sources = {}; files = {}; transforms = []; expectations = []
    with zipfile.ZipFile(frozen.ACCEPTED/'not_so_japan_toge.zip') as accepted, zipfile.ZipFile(failed_zip) as old:
        original = {r['name']:r for n in accepted.namelist() if n.endswith('/items.level.json') for r in frozen.lines(accepted.read(n))}
        buckets = {n:frozen.lines(old.read(n)) for n in old.namelist() if n.endswith('/items.level.json')}
        rows = {r['name']:r for records in buckets.values() for r in records}
        replacements = {}
        for stage,label in frozen.SOURCES.items():
            with zipfile.ZipFile(frozen.SOURCE/(label+'.zip')) as z:
                sources[stage] = {r['_member']+':'+str(r['_line']):r for r in frozen.load_scene_records(z)}
                if len(sources[stage]) != (1047 if stage=='akina' else 1401): raise ValueError('Source coverage changed')
                for row in ledger:
                    if row['stage'] != stage or row.get('effective_position') is None: continue
                    source = sources[stage][row['source']]; name = row['generated_name']
                    corrected, used = native.spatial_record(original[name], source, placements[stage], evidence)
                    expected = independent.verify_scene_record(corrected, source, original[name], placements[stage], evidence)
                    replacements[name] = corrected
                    row['failed_release_effective_position'] = row['effective_position']
                    row['failed_release_effective_rotation'] = row.get('effective_rotation')
                    row['effective_position'] = corrected['position']
                    row['effective_rotation'] = corrected.get('rotationMatrix')
                    row['transform_contract'] = native.SCHEMA
                    expectations.append(dict(id=name, **{'class':source['class']}, **expected))
                    transforms.append({'stage':stage,'source':row['source'],'name':name,'class':source['class'],
                        'original_serialized_transform': {k:source[k] for k in ('position','rotationMatrix','scale','nodes') if k in source},
                        'failed_transform':{k:rows[name][k] for k in ('position','rotationMatrix','scale','nodes') if k in rows[name]},
                        'corrected_transform':{k:corrected[k] for k in ('position','rotationMatrix','scale','nodes') if k in corrected},
                        'defaults_used':used,'nontransform_canonical_fields_unchanged':True})
                site = frozen.BASE+('akagi.city.sites.json' if stage=='akagi' else 'city.sites.json')
                site_old = json.loads(old.read(site)); source_site = json.loads(z.read('levels/'+label+'/city.sites.json'))
                if source_site['locations'] or source_site['zones']: raise ValueError('Unsupported site scope')
                if len(source_site['parkingSpots']) != len(site_old['parkingSpots']): raise ValueError('Parking coverage changed')
                for i,(src,dest) in enumerate(zip(source_site['parkingSpots'],site_old['parkingSpots'])):
                    before = copy.deepcopy(dest)
                    dest['pos'] = native.transform_position(src['pos'],placements[stage])
                    dest['rot'] = native.transform_source_quaternion_xyzw(src['rot'],placements[stage])
                    if any(dest.get(k)!=v for k,v in before.items() if k not in ('pos','rot')): raise ValueError('Parking metadata changed')
                    transforms.append({'stage':stage,'source':site+':parking:'+str(i),'class':'SiteParking',
                                       'failed_transform':before,'corrected_transform':dest,'source_record':src})
                files[site] = json_bytes(site_old)
        pm = frozen.load(frozen.PLANAR/'manifest.json')
        plane_rows, plane_report, probes = planar_correction(old, pm['stages'], placements, sources, rows)
        replacements.update(plane_rows)
        for item in ledger:
            if item['class']=='TerrainBlock':
                item['generated_orientation_contract']=native.SCHEMA
                item['corrected_planar_scene']=plane_rows['p35_'+item['stage']+'_terrain_planar_v1']
        for name,row in plane_rows.items():
            transforms.append({'class':'ApprovedOptionBPlane','name':name,'failed_transform':rows[name],'corrected_transform':row})
        # Marker positions are independently recomputed; geometry/materials unchanged.
        marker_verification = []
        for stage,result in plane_report.items():
            for i,corner in enumerate(result['corners_world_m']):
                name = 'p35i_'+stage+'_corner_'+str(i); marker = copy.deepcopy(rows[name])
                expected = np.array(corner)+[0,0,.2]
                marker['position'] = expected.tolist(); replacements[name] = marker
                marker_verification.append({'name':name,'position_m':expected.tolist(),
                    'old_delta_m':float(np.linalg.norm(np.array(rows[name]['position'])-expected)), 'collisionType':marker['collisionType']})
        for member,records in buckets.items():
            changed = [replacements.get(row['name'],row) for row in records]
            if changed != records: files[member] = frozen.ndjson(changed)
        # Original accepted payloads and P33 generated geometry are not emitted.
        if any(n.endswith(('.dae','.forest4.json','.dds','.materials.json')) for n in files): raise ValueError('Unexpected asset conversion')
        source_counts = collections.Counter(r['class'] for r in transforms)
        if source_counts['TSStatic']!=2354 or len(ledger)!=2448: raise ValueError('Source disposition incomplete')
        report = {'schema':'nsjt-p35r-scene-recovery/2','native_transform_contract':native.SCHEMA,
            'base_package':str(failed_zip),'base_package_sha256':FAILED_SHA,'level':'not_so_japan_toge',
            'runtime_ready':False,'full_integrated_package_built':False,
            'blockers':['Forest JSON source/candidate native bases require a bounded witness',
                        'Source/corridor clearance must use independently requalified geometry',
                        'Corrected integrated native rendering/contact/traversal untested'],
            'source_records':2448,'source_TSStatic':2354,'forest_placements_retained':69337,
            'forest_files_modified':0,'forest_orientation_accepted':False,'stage_placements':placements,
            'transform_ledger_records':len(transforms),'class_counts':dict(source_counts),
            'geometry_material_texture_payloads_modified':0,'canonical_registry_changed':False,
            'generated_P33_payloads_changed':False,'files':{n:digest(b) for n,b in sorted(files.items())},
            'corner_markers':marker_verification,
            'source_dispositions_retained':len(ledger),'original_zip_runtime_dependencies':[]}
    return files,report,transforms,ledger,plane_report,expectations,probes


def build(output=OUT):
    output = Path(output)
    if output.exists(): raise ValueError('Fresh versioned output required')
    files,report,transforms,ledger,planes,expected,probes = prepare()
    output.mkdir(parents=True)
    for n,payload in files.items():
        dest = output/'overlay'/n; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(payload)
    for filename,value in [('manifest.json',report),('transformation_ledger.json',transforms),
                           ('source_disposition.json',ledger),('planes.json',planes),
                           ('source_native_expectations.json',expected),('planar_probes.json',probes)]:
        (output/filename).write_bytes(json_bytes(value))
    (output/'NOT_RUNTIME_READY.txt').write_text('Scene-only recovery component. Forest contract unresolved. Never stage alone.\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=OUT);args=p.parse_args()
    result=build(args.output);print(json.dumps(result))
