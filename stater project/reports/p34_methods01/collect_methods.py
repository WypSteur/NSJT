"""Read-only installed/source evidence and analytic query points; never launches BeamNG."""
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from p1_geometry import load_scene_records
from p24_forest_terrain import parse_terrain

INSTALL = Path('D:/SteamLibrary/steamapps/common/BeamNG.drive')
PLACEMENTS = Path('D:/NotSoJapanToge_Geodata/p33/engineering03/haruna_akagi_3_7500_3301/placements.json')
OUT = Path(__file__).resolve().parent


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()


def excerpt(relative, needles):
    p = INSTALL / relative
    lines = p.read_text(encoding='utf-8-sig').splitlines()
    matches = []
    for needle in needles:
        indices = [i for i, v in enumerate(lines) if needle in v]
        if not indices:
            raise ValueError('Required installed call absent: ' + needle)
        matches.extend({'needle': needle, 'line': i + 1,
                        'excerpt': '\n'.join(lines[max(0, i-2):i+4])} for i in indices)
    return {'file': str(p), 'sha256': sha(p), 'matches': matches,
            'status': 'Observed installed Lua consumer; native C++ implementation not supplied'}


def mm(a, b):
    return [[sum(a[i][k]*b[k][j] for k in range(2)) for j in range(2)] for i in range(2)]


def mv(a, v):
    return [sum(a[i][j]*v[j] for j in range(2)) for i in range(2)]


def inv(a):
    d = a[0][0]*a[1][1]-a[0][1]*a[1][0]
    return [[a[1][1]/d, -a[0][1]/d], [-a[1][0]/d, a[0][0]/d]]


def write_once(name, value):
    p = OUT / name
    b = (json.dumps(value, indent=2, sort_keys=True)+'\n').encode()
    if p.exists() and p.read_bytes() != b:
        raise ValueError('Evidence differs; preserve old output and use a fresh report directory')
    p.write_bytes(b)
    return {'file': str(p), 'sha256': sha(p)}


def main():
    placements = json.loads(PLACEMENTS.read_text())
    observed = {
        'schema': 'nsjt-p34-method-evidence/1',
        'operation': 'Offline read-only evidence extraction; no runtime/staging/install/profile writes',
        'executable': {'file': str(INSTALL/'Bin64/BeamNG.drive.x64.exe'), 'sha256': sha(INSTALL/'Bin64/BeamNG.drive.x64.exe')},
        'placements': {'file': str(PLACEMENTS), 'sha256': sha(PLACEMENTS), 'value': placements},
        'installed_lua': {}, 'source_stages': {},
    }
    specs = {
        'lua/ge/extensions/core/terrain.lua': ['terrain = scenetree.findObject(terrains[1])', 'return terrain:getHeight(point)', 'return terrain:getNormal(point, true, true)'],
        'lua/ge/extensions/editor/terrainEditor.lua': ['local mtls = terrainBlock:getMaterials()', 'terrainBlock:getHeight(vec3(hit.pos.x,hit.pos.y,0)) - terrainBlock:getPosition().z'],
        'lua/ge/extensions/editor/roadArchitect/terraform.lua': ['te = fallbackTerrainEditor or TerrainEditor()', 'local extents = tb:getWorldBox():getExtents()', 'te:worldToGridByPoint2I', 'te:gridToWorldByPoint2I'],
        'lua/ge/extensions/editor/api/object.lua': ['local wPos = mat:getColumn(3)'],
        'lua/ge/extensions/util/tileBake.lua': ['out:setColumn(0, m:getColumn(0))', 'out:setColumn(1, m:getColumn(1))', 'out:setColumn(2, m:getColumn(2))', 'out:setColumn(3, m:getColumn(3))', 'scaledTransform(obj:getTransform(), obj:getScale())'],
        'lua/ge/extensions/util/screenshotCreator/vehicleSetup.lua': ['tonumber(castRayStatic(rayStart, vec3(0, 0, -1), rayLength))', 'if distance and distance >= 0 and distance < rayLength then'],
        'lua/ge/spawn.lua': ['if castRayStatic(intendedPos, rayDir, rayLength) >= rayLength then'],
        'lua/ge/extensions/gameplay/util/routeGenerator.lua': ['local minE = worldBox.minExtents', 'local maxE = worldBox.maxExtents'],
        'lua/ge/extensions/editor/masterSpline/autoRoadGen.lua': ['local cellSize = tb:getSquareSize()'],
        'lua/ge/extensions/ui/uiNavi.lua': ['local blockSize = terr:getWorldBlockSize()'],
    }
    for relative, needles in specs.items():
        observed['installed_lua'][relative] = excerpt(relative, needles)
    points = {'schema': 'nsjt-p34-footprint-proposal/1', 'status': 'Proposed analytic points; no native evidence',
              'definition': 'Original near-identity XY matrix A retained; yaw B=R*A. All point memberships computed by exact 2x2 inverses. Negative-y or negative-x exclusion does not depend on choice of far-edge 255 vs256 convention.',
              'instances': []}
    offsets = {'akina_reference': [0,12000,0], 'akina_p33': [0,0,0],
               'akagi_reference': [0,12000,0], 'akagi_p33': [0,0,0]}
    aabbs = []
    for stage, archive in [('akina','gameproject_akina_day_dry.zip'), ('akagi','gameproject_akagi.zip')]:
        path = Path('D:/Initial D The Arcade Map Ports') / archive
        before = sha(path)
        with zipfile.ZipFile(path) as z:
            records = load_scene_records(z)
            terrain = next(r for r in records if r.get('class') == 'TerrainBlock')
            payload = z.read(terrain['terrainFile'].lstrip('/'))
            terrain_summary = parse_terrain(payload)
            selected = []
            for cls in ('TSStatic','SFXEmitter','SFXSpace'):
                choices = [r for r in records if r.get('class') == cls and ('position' not in r or 'rotationMatrix' not in r)]
                if cls == 'TSStatic':
                    choices = sorted(choices, key=lambda r: (not ('position' not in r and 'rotationMatrix' not in r),r['_member'],r['_line']))[:1]
                for r in choices:
                    selected.append({'record': r, 'omitted_fields': [k for k in ('position','rotationMatrix','scale') if k not in r]})
        after = sha(path)
        assert before == after
        observed['source_stages'][stage] = {'archive': str(path), 'sha256_before': before, 'sha256_after': after,
                                          'terrain_record': terrain, 'terrain_payload': terrain_summary,
                                          'source_qualified_default_witnesses': selected}
        matrix = terrain['rotationMatrix']
        A = [[matrix[0],matrix[1]],[matrix[3],matrix[4]]]
        theta = math.radians(placements[stage]['yaw_degrees'])
        c, s = math.cos(theta), math.sin(theta)
        R = [[c,-s],[s,c]]
        B = mm(R,A)
        u = .9 * 255 * terrain['squareSize']
        d = abs(s)*u/2
        # Rotated-only on bottom edge; unrotated-only on left edge.
        local_rot_only = [u,d]
        rot_only = mv(B,local_rot_only)
        unrot_only = mv(A,[d,u])
        candidate_offsets = [('both_inside',mv(B,[u/2,u/2])),
                             ('rotated_only',rot_only), ('unrotated_only',unrot_only),
                             ('both_outside',[-100,-100])]
        for kind in ('reference','p33'):
            name = stage+'_'+kind
            off = offsets[name]
            stage_p = terrain['position']
            if kind == 'p33':
                pxy = mv(R,stage_p[:2])
                pos = [pxy[0]+placements[stage]['translation_xyz_m'][0]+off[0],
                       pxy[1]+placements[stage]['translation_xyz_m'][1]+off[1],
                       stage_p[2]+placements[stage]['translation_xyz_m'][2]+off[2]]
                M = B
            else:
                pos = [stage_p[i]+placements[stage]['translation_xyz_m'][i]+off[i] for i in range(3)]
                M = A
            rows=[]
            for label,delta in candidate_offsets:
                qA,qB = mv(inv(A),delta),mv(inv(B),delta)
                inA = all(0 < x < 255*terrain['squareSize'] for x in qA)
                inB = all(0 < x < 255*terrain['squareSize'] for x in qB)
                expected = {'both_inside':(True,True), 'rotated_only':(False,True),
                            'unrotated_only':(True,False), 'both_outside':(False,False)}[label]
                assert (inA,inB) == expected
                rows.append({'label':label, 'world_xy_m':[pos[i]+delta[i] for i in range(2)],
                             'in_unrotated_local_xy_m':qA,'in_rotated_local_xy_m':qB,
                             'expected_unrotated_inside':inA,'expected_rotated_inside':inB,
                             'expected_actual_inside':inB if kind=='p33' else inA,
                             'ray_start_z_m':pos[2]+100, 'ray_length_m':200,
                             'plane_Z_hypothesis_m':pos[2]})
            L=256*terrain['squareSize']
            corners = [[pos[i]+v[i] for i in range(2)] for v in (mv(M,xy) for xy in itertools.product((0,L),repeat=2))]
            aabb=[[min(v[i] for v in corners) for i in range(2)], [max(v[i] for v in corners) for i in range(2)]]
            aabbs.append((name,aabb))
            points['instances'].append({'name':name, 'diagnostic_only_translation_m':off,
                                        'terrain_position_m':pos,'xy_matrix':M,'nominal_aabb_xy_m':aabb,
                                        'query_points':rows})
    gaps=[]
    for (an,a),(bn,b) in itertools.combinations(aabbs,2):
        dx=max(a[0][0]-b[1][0],b[0][0]-a[1][0],0)
        dy=max(a[0][1]-b[1][1],b[0][1]-a[1][1],0)
        distance=math.hypot(dx,dy)
        assert distance>100
        gaps.append({'a':an,'b':bn,'aabb_gap_m':distance})
    points['pairwise_nominal_aabb_gaps']=gaps
    print(json.dumps([write_once('methods.local.json',observed),write_once('footprint_points.local.json',points)]))


if __name__ == '__main__':
    main()
