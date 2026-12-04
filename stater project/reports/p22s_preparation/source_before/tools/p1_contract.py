"""P1 metadata integrity checks, independent of BeamNG runtime."""
import re
import numpy as np


def catalog_errors(catalog,dependencies=None):
    errors=[]
    if catalog.get('in_game_verified') is not False:errors.append('P1 must not claim game verification')
    stages=catalog.get('stages',[])
    if len({s['stage_id'] for s in stages})!=len(stages):errors.append('duplicate stage IDs')
    for stage in stages:
        sid=stage['stage_id'];sha=stage['source_sha256'];assets=stage.get('assets',[])
        if not re.fullmatch('[0-9a-f]{64}',sha):errors.append(sid+': invalid source hash')
        by_member={a['member']:a for a in assets}
        if len(by_member)!=len(assets):errors.append(sid+': duplicate member identity')
        if len({a['asset_id'] for a in assets})!=len(assets):errors.append(sid+': duplicate asset ID')
        for asset in assets:
            if asset['asset_id']!=sha+':'+asset['member']:errors.append(sid+': asset/source ID mismatch')
            for instance in asset.get('scene_instances',[]):
                matrix=np.asarray(instance['transform'],float)
                if matrix.shape!=(4,4) or not np.isfinite(matrix).all():errors.append(sid+': invalid instance matrix')
        endpoint_ids=[]
        for endpoint in stage.get('endpoints',[]):
            endpoint_ids.append(endpoint['endpoint_id'])
            if endpoint['validation'].get('in_game_verified') is not False:errors.append(sid+': endpoint game claim')
            if endpoint.get('position_m') is None:
                if endpoint.get('status')!='Unknown':errors.append(sid+': absent measurement not Unknown')
                continue
            origin=endpoint.get('support_origin',{})
            asset=by_member.get(origin.get('asset_member'))
            if asset is None:
                errors.append(sid+': endpoint asset reference unresolved');continue
            primitives=[p for p in asset['primitives'] if p['geometry_id']==origin['geometry_id'] and
                        p['primitive_index']==origin['primitive_index'] and p['node_path']==origin['node_path']]
            if not primitives or not 0<=origin['triangle_index']<primitives[0]['triangle_count']:
                errors.append(sid+': endpoint triangle reference invalid')
            if not any(i['scene']==origin['scene'] and i['geometry_id']==origin['geometry_id'] and
                       i['primitive_index']==origin['primitive_index'] for i in asset['scene_instances']):
                errors.append(sid+': endpoint scene instance unresolved')
            t=np.asarray(endpoint['outward_tangent_unit']);n=np.asarray(endpoint['surface_normal_unit'])
            b=np.asarray(endpoint['support_barycentric'])
            if not np.isfinite(endpoint['position_m']).all() or not np.isclose(np.linalg.norm(t),1) or not np.isclose(np.linalg.norm(n),1) or abs(t@n)>1e-6:
                errors.append(sid+': invalid endpoint vector geometry')
            if b.shape!=(3,) or np.min(b)<-1e-7 or abs(b.sum()-1)>1e-6:errors.append(sid+': invalid barycentric coordinates')
            if endpoint['semantic_surface_horizontal_width_m']<=0 or endpoint.get('drivable_width_m') is not None:
                errors.append(sid+': invalid width or unverified drivable-width claim')
            if endpoint['validation'].get('static_candidate_checks_passed') is not True:errors.append(sid+': static endpoint check failed')
        if len(set(endpoint_ids))!=len(endpoint_ids):errors.append(sid+': duplicate endpoints')
    if dependencies is not None:
        dstages={s['stage_id']:s for s in dependencies['stages']}
        if set(dstages)!={s['stage_id'] for s in stages}:errors.append('dependency stage mismatch')
        for stage in stages:
            dep=dstages.get(stage['stage_id'])
            if dep is None:continue
            if dep['archive_sha256']!=stage['source_sha256']:errors.append('dependency source hash mismatch')
            if dep['parse_errors'] or dep['duplicate_casefold_members']:errors.append('dependency parse/identity failure')
            if dep['internal_dae_unresolved_count']:errors.append('unresolved internal geometry reference')
            for dae in dep['dae']:
                for binding in dae['instance_materials']:
                    if not binding['target_resolves'] or not binding['material_definition_candidates']:
                        errors.append('unresolved DAE material binding')
            if len(dep['dae'])!=len(stage['assets']):errors.append('DAE catalog coverage mismatch')
            expected=sum(f['instance_count'] for f in dep['forest'])
            actual=stage.get('forest_transform_assessment',{}).get('placement_count')
            if actual!=expected:errors.append('forest placement count mismatch')
    return errors
