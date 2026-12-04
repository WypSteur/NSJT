"""Compose qualified local generated patches without freezing generated XYZ.

Original stage assets are not inputs to the mutable vertex pool. Every branch
shares the R3 generated prefix. Conflicting edits, metadata loss and accidental
movement of another branch's added geometry reject rather than silently weld.
Scene serialization reuses the established incremental terrain compiler.
"""
from pathlib import Path
import argparse,json,copy
import numpy as np
from p40_context import DATA,load,save,sha
from p40r5_composition import merge
from p40r3_composition import finite_distance


def compose_generated(base,branches,*,superseded_deletions=None):
    branches=list(branches)
    labels=[label for label,_ in branches]
    if len(set(labels))!=len(labels):raise ValueError('Unique branch identities required')
    n=len(base['vertices']);original=np.asarray(base['vertices']);shared=original.copy();claimed=np.zeros(n,bool);edits={}
    for label,branch in branches:
        points=np.asarray(branch['vertices'])
        if points.ndim!=2 or points.shape[1]!=3 or len(points)<n or not np.isfinite(points).all():
            raise ValueError('Valid generated common-prefix XYZ required')
        changed=np.any(points[:n]!=original,axis=1)
        if np.any(changed&claimed&np.any(points[:n]!=shared,axis=1)):
            raise ValueError('Conflicting generated XYZ branch controls')
        shared[changed]=points[:n][changed];claimed|=changed;edits[label]=changed
    keys={tuple(f)for f in np.asarray(base['triangles'])};normalized=[]
    for label,branch in branches:
        # A retained old face intentionally sees shared generated edits. An
        # independently constructed new face cannot be silently deformed.
        added=np.array([max(f)>=n or tuple(f)not in keys for f in branch['triangles']])
        ids=np.unique(np.asarray(branch['triangles'])[added]);ids=ids[ids<n]
        external=claimed&~edits[label]
        if len(ids)and external[ids].any():raise ValueError('Another branch edit moves independently constructed geometry: '+label)
        lineage={tuple(f):i for i,f in enumerate(base['triangles'])}
        for i,f in enumerate(branch['triangles']):
            old=lineage.get(tuple(f))
            if old is not None and branch['parent_triangle'][i]!=base['parent_triangle'][old]:
                raise ValueError('Retained face source lineage changed: '+label)
        b={k:np.asarray(v).copy()for k,v in branch.items()};b['vertices'][:n]=shared;normalized.append((label,b))
    reference={k:np.asarray(v).copy()for k,v in base.items()};reference['vertices']=shared
    result,report=merge(reference,normalized,superseded_deletions=superseded_deletions)
    report.update(shared_generated_vertices_changed=int(claimed.sum()),
        maximum_generated_xyz_change_m=float(np.linalg.norm(shared-original,axis=1).max(initial=0)),
        original_stage_assets_mutated=False,original_generated_prefix_was_not_immutable=True)
    return result,report


def chunk_manifest(data,prior_chunks):
    """One contiguous generated owner range, preserving inherited collision."""
    result={k:np.asarray(v).copy()for k,v in data.items()}
    order=np.argsort(result['owners'],kind='stable');count=len(order)
    for key,value in list(result.items()):
        if key!='vertices'and len(value)==count:result[key]=value[order]
    old={int(c['owner']):c for c in prior_chunks};chunks=[]
    for owner in np.unique(result['owners']):
        owner=int(owner);ids=np.flatnonzero(result['owners']==owner)
        c=copy.deepcopy(old.get(owner,{'owner':owner,'id':'p40r6_generated_'+str(owner),
            'collisionType':'Visible Mesh Final','provenance':'Project-owned finite R6 generated construction'}))
        c['triangle_range']=[int(ids[0]),int(ids[-1]+1)];chunks.append(c)
    return result,chunks


def finite_collision_ledger(data,chunks,source_triangles,source_consumer,source_facets,tolerance=1e-7):
    """Only actual coplanar finite source coverage can delegate collision.

    Visual-only inherited chunks are not new delegated claims. All vertices
    of each triangle must lie in one convex source facet; no infinite planes,
    source-name matches or area-only threshold qualifies ownership.
    """
    from p40r2_build import source_collision_overrides
    delegated=source_collision_overrides(chunks,data['collision_enabled']);ids=np.flatnonzero(delegated)
    src=np.asarray(source_triangles);claims=[]
    if not source_consumer or len(src)!=len(source_facets):raise ValueError('Typed actual physical source claim required')
    for i in ids:
        q=data['vertices'][data['triangles'][i]];matches=[]
        for j,s in zip(source_facets,src):
            error=finite_distance(q,np.repeat(s[None],3,axis=0))
            if np.max(error)<=tolerance:matches.append(int(j))
        if not matches:raise ValueError('Delegated generated triangle lacks actual finite coplanar source support')
        claims.append({'generated_triangle':int(i),'source_facets':matches})
    return {'schema':'nsjt-p40r6-typed-source-collision-ownership/1','source_owned_patches':[
        {'source_consumer':source_consumer,'source_facets':sorted(set(j for r in claims for j in r['source_facets'])),
         'generated_triangles':ids.tolist(),'verification':'Verified exact coplanar source physical ownership',
         'finite_triangle_claims':claims}]if len(ids)else[],'source_payload_changed':False}


def build(config,output):
    config,output=Path(config),Path(output)
    if output.exists():raise ValueError('Fresh R6 composition output required')
    cfg=load(config);basepath=DATA/'p40r3/coverage_composition03/geometry.npz';base=dict(np.load(basepath))
    old=load(basepath.parent/'manifest.json');flags={int(c['owner']):c['collisionType']!='None'for c in old['chunks']}
    base['collision_enabled']=np.array([flags[int(i)]for i in base['owners']],bool);branches=[];inputs={str(basepath):sha(basepath),str(config):sha(config)}
    for row in cfg['branches']:
        p=Path(row['geometry'])
        if sha(p)!=row['sha256']:raise ValueError('Branch geometry changed before composition')
        branches.append((row['id'],dict(np.load(p))));inputs[str(p)]=sha(p)
    geometry,report=compose_generated(base,branches,superseded_deletions={k:set(v)for k,v in cfg.get('superseded_deletions',{}).items()})
    geometry,chunks=chunk_manifest(geometry,old['chunks'])
    from p40r2_scenery import SourceCache
    cache=SourceCache()
    try:
        c='p24_akina_e4e9712cbb408139ee92';s=cache.get(c)
        if s['record'].get('collisionType')!='Visible Mesh Final':raise ValueError('Source owner physical configuration changed')
        ownership=finite_collision_ledger(geometry,chunks,s['triangles'][[507]],c,[507])
    finally:cache.close()
    output.mkdir(parents=True);np.savez_compressed(output/'geometry.npz',**geometry);save(output/'collision_ownership.json',ownership)
    report.update(schema='nsjt-p40r6-local-composition/1',inputs=inputs,tool_sha256=sha(Path(__file__)),
        geometry_sha256=sha(output/'geometry.npz'),native_ready=False,
        qualification='Engineering composition only; all mandatory actual combined gates required')
    save(output/'report.json',report)
    save(output/'manifest.json',{'schema':'nsjt-p40r6-composition/1','chunks':chunks,'input_hashes':inputs,
        'output_hashes':{'geometry.npz':sha(output/'geometry.npz')},'collision_ownership_sha256':sha(output/'collision_ownership.json'),
        'report_sha256':sha(output/'report.json'),'native_ready':False})
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output',required=True);a=p.parse_args();print(json.dumps(build(a.config,a.output)))
