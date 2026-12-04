"""Conflict-rejecting composition of actual generated-only branch patches.

Each branch shares the immutable R3 generated vertex prefix. Face identity is
the exact ordered source index tuple, never an approximate spatial match.
Independent branches may not replace the same facet or disagree on a vertex.
This composes engineering geometry, not a native-ready world release.
"""
from pathlib import Path
import argparse,json
import numpy as np
from p40_context import DATA,load,save,sha


FIELDS=('owners','roles','parent_triangle','collision_enabled')


def merge(base,branches,*,superseded_deletions=None):
    n=len(base['vertices']);bv=np.asarray(base['vertices']);bt=np.asarray(base['triangles'])
    keys=[tuple(f)for f in bt]
    if len(set(keys))!=len(keys):raise ValueError('Ambiguous original indexed face identities')
    original={key:i for i,key in enumerate(keys)}
    vertices=bv.copy();touched=np.zeros(n,bool);removed=set();new=[];records=[];nextowner=int(np.max(base['owners']))+1
    for label,branch in branches:
        v=np.asarray(branch['vertices']);t=np.asarray(branch['triangles'])
        if len(v)<n or not np.isfinite(v).all()or t.ndim!=2 or t.shape[1]!=3 or np.any(t<0)or np.any(t>=len(v)):
            raise ValueError('Finite common generated prefix and valid indexed faces required')
        if any(np.asarray(branch[k]).shape!=(len(t),)for k in FIELDS):raise ValueError('Typed per-facet branch fields required')
        if not np.array_equal(v[:n,:2],bv[:,:2]):raise ValueError('Branch changes original generated XY prefix')
        changed=np.any(v[:n]!=bv,axis=1)
        conflict=changed&touched&np.any(v[:n]!=vertices[:n],axis=1)
        if conflict.any():raise ValueError('Conflicting generated vertex edits: '+label)
        vertices[:n][changed]=v[:n][changed];touched|=changed
        retained=set();added=[]
        for i,f in enumerate(t):
            key=tuple(f)
            if max(f)<n and key in original:
                for field in ('collision_enabled','owners','roles'):
                    if branch[field][i]!=base[field][original[key]]:
                        raise ValueError('Unapproved retained-face '+field+' change: '+label)
                retained.add(original[key]);continue
            added.append(i)
        deleted=set(range(len(bt)))-retained
        overlap=removed&deleted
        approved=set((superseded_deletions or {}).get(label,()))
        if overlap-approved:raise ValueError('Overlapping generated facet replacements: '+label)
        removed|=deleted
        offset=len(vertices)-n;mapping=np.r_[np.arange(n),np.arange(n,len(v))+offset]
        vertices=np.r_[vertices,v[n:]]
        fields={k:np.asarray(branch[k])[added]for k in FIELDS}
        remap={}
        for owner in sorted(set(int(x)for x in fields['owners'])-set(int(x)for x in base['owners'])):
            remap[owner]=nextowner;fields['owners'][fields['owners']==owner]=nextowner;nextowner+=1
        new.append((mapping[t[added]],fields,np.full(len(added),label)))
        records.append({'branch':label,'changed_original_vertices':int(changed.sum()),
            'replaced_original_faces':len(deleted),'added_faces':len(added),'added_vertices':len(v)-n,
            'explicit_superseded_deletions':sorted(overlap),'branch_owner_remapping':remap})
    keep=np.array([i for i in range(len(bt))if i not in removed],int)
    out={'vertices':vertices,'triangles':np.concatenate([bt[keep]]+[r[0]for r in new]),
        **{k:np.concatenate([np.asarray(base[k])[keep]]+[r[1][k]for r in new])for k in FIELDS},
        'original_face':np.r_[keep,np.full(sum(len(r[0])for r in new),-1)],
        'branch':np.concatenate([np.full(len(keep),'retained')]+[r[2]for r in new])}
    return out,{'branches':records,'faces':len(out['triangles']),'vertices':len(vertices),
        'changed_original_generated_vertices':int(touched.sum()),'readiness':'Partial engineering composition; mandatory interfaces/contacts unresolved'}


def build(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh composition output required')
    paths={'base':DATA/'p40r3/coverage_composition03/geometry.npz',
        'infrastructure':DATA/'p40r5/infrastructure04/geometry.npz',
        'adaptive':DATA/'p40r5/adaptive12/geometry.npz',
        'lower_interfaces':DATA/'p40r5/interfaces03/lower_geometry.npz'}
    base=dict(np.load(paths['base']))
    manifest=load(paths['base'].parent/'manifest.json');flags={int(c['owner']):c['collisionType']!='None'for c in manifest['chunks']}
    base['collision_enabled']=np.array([flags[int(i)]for i in base['owners']],bool)
    # The R4 X trim removes one tiny original protrusion. The adaptive domain
    # now reconstructs this same facet; do not reinsert or apply the old trim a
    # second time. This explicit identity is reviewed, never a generic overlap
    # waiver. Actual final topology still requires independent requery.
    x=load(DATA/'p40r5/interfaces03/construction_lineage.json')['x']['removed_input_face']
    if x not in np.load(DATA/'p40r5/adaptive12/selected_original_faces.npy'):
        raise ValueError('Expected explicit superseded X trim is not in adaptive domain')
    result,report=merge(base,[(label,dict(np.load(path)))for label,path in paths.items()if label!='base'],
        superseded_deletions={'lower_interfaces':{int(x)}})
    output.mkdir(parents=True);np.savez_compressed(output/'geometry.npz',**result)
    report.update(schema='nsjt-p40r5-partial-composition/1',inputs={str(p):sha(p)for p in paths.values()},
        tool_sha256=sha(Path(__file__)),geometry_sha256=sha(output/'geometry.npz'),native_ready=False,
        excluded_blocked_patch='interfaces03 sample1822; incomplete boundary closure, not silently accepted')
    save(output/'report.json',report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();print(json.dumps(build(a.output)))
