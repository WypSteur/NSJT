"""Conditional full-region spatial checks using retained geometry and source data."""
import itertools
import json
from pathlib import Path
import zipfile
import numpy as np
from p25_build import ROOT, read
from p25_scene import TRANSLATION
from p1_geometry import load_scene_records


def union(boxes):
    return {'min_xyz':np.min([b['min_xyz'] for b in boxes],axis=0).tolist(),
            'max_xyz':np.max([b['max_xyz'] for b in boxes],axis=0).tolist()}


def run(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh spatial evidence directory required')
    geometry=read(ROOT/'reports/p1/pilot_geometry_catalog.json')
    frozen=read(ROOT/'reports/p25_independent_qa/baseline.local.json')
    stages={}
    for key,pilot,shift in [('gameproject_akina_day_dry','akina',[0,0,0]),('gameproject_akagi','akagi',TRANSLATION)]:
        g=next(s for s in geometry['stages'] if s['stage_id']==key)
        source=ROOT.parent/'Initial D The Arcade Map Ports'/(key+'.zip')
        assets={a['member'].lower():a for a in g['assets']}
        with zipfile.ZipFile(source) as z:
            records=load_scene_records(z)
            definitions=json.loads(z.read('levels/'+key+'/art/forest/managedItemData.json'))
            spheres=[]
            for member in sorted(z.namelist()):
                if not member.endswith('.forest4.json'):continue
                for line in z.read(member).splitlines():
                    r=json.loads(line);a=assets[definitions[r['type']]['shapeFile'].lstrip('/').lower()]
                    b=a['local_instantiated_bounds']
                    radius=max(np.linalg.norm(p) for p in itertools.product(*zip(b['min_xyz'],b['max_xyz'])))
                    # Frobenius norm upper-bounds either matrix convention's
                    # operator norm; conservative, not an invented native box.
                    radius*=abs(r['scale'])*np.linalg.norm(np.asarray(r['rotationMatrix']).reshape(3,3),'fro')
                    pos=np.asarray(r['pos'])+shift
                    spheres.append({'min_xyz':(pos-radius).tolist(),'max_xyz':(pos+radius).tolist()})
            sounds=[]
            for r in records:
                if r['class'] not in ('SFXSpace','SFXEmitter'):continue
                if r.get('is3D') is False:continue
                if 'position' not in r:raise ValueError('Unreviewed local sound position default')
                p=np.asarray(r['position'])+shift
                radius=r.get('maxDistance',0) if r['class']=='SFXEmitter' else float(np.linalg.norm(r['scale']))
                sounds.append({'source':r['_member']+':'+str(r['_line']), 'class':r['class'],
                    'conservative_sphere':{'min_xyz':(p-radius).tolist(),'max_xyz':(p+radius).tolist()},
                    'scope':'Declared maxDistance sphere or scale-vector norm; native SFXSpace rolloff/box semantics remain Unknown'})
            terrain=next(r for r in records if r['class']=='TerrainBlock')
            p=np.asarray(terrain['position'])+shift;extent=256*terrain['squareSize']
            box={'min_xyz':p.tolist(),'max_xyz':(p+[extent,extent,0]).tolist()}
        stages[pilot]={'retained_static_categories':frozen['conditional_translated_bounds'][pilot],
            'forest_conservative_geometry_envelope':union(spheres),'forest_placements':len(spheres),
            'terrain_conservative_256_cell_extent':box,'terrain_actual_sample_grid_cells':255,
            'local_sound_scopes':sounds}
    core='gameproject_statics_excluding_skybox_and_distantview'
    gap=stages['akagi']['retained_static_categories'][core]['min_xyz'][0]-stages['akina']['retained_static_categories'][core]['max_xyz'][0]
    road='primary_semantic_road_surface'
    road_gap=stages['akagi']['retained_static_categories'][road]['min_xyz'][0]-stages['akina']['retained_static_categories'][road]['max_xyz'][0]
    result={'schema':'nsjt-p25-spatial-1','status':'Conditional static engineering envelopes, not native bounds',
        'placement':{'akina':[0,0,0],'akagi':TRANSLATION,'yaw':0,'scale':1,'artistic_layout':False},
        'stages':stages,'core_scenery_x_gap_m':gap,'primary_road_x_gap_m':road_gap,
        'background_envelopes_overlap':True,'sound_scopes_overlap_possible':True,
        'policy':'Keep original background geometry; do not move regions kilometres further merely to avoid sky bounds',
        'limitations':['Retained TSStatic geometry assumes origin for omitted positions; native witness assertion required',
            'Forest envelope includes mesh extent via orientation-independent conservative sphere, not native culling bounds',
            'Terrain extent is conservative and almost-identity source rotation retained; not physical contact proof',
            'Overlapping ambience/distant backgrounds require native visual/audio inspection; no geometry trimming authorized']}
    output.mkdir(parents=True);(output/'spatial.local.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig,ax=plt.subplots(figsize=(12,7))
    colors={'akina':'#167e91','akagi':'#d87928'}
    for stage,row in stages.items():
        for label,b,style in [('core scenery',row['retained_static_categories'][core],'-'),
                              ('road',row['retained_static_categories'][road],'-'),
                              ('forest envelope',row['forest_conservative_geometry_envelope'],'--'),
                              ('flat terrain',row['terrain_conservative_256_cell_extent'],':')]:
            x,y=b['min_xyz'][:2];dx,dy=np.asarray(b['max_xyz'][:2])-b['min_xyz'][:2]
            ax.add_patch(Rectangle((x,y),dx,dy,fill=False,color=colors[stage],linestyle=style,lw=2 if label=='road' else 1,
                                   label=stage.title()+' '+label))
    ax.autoscale();ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_xlabel('World X (m)');ax.set_ylabel('World Y (m)')
    ax.set_title('P2.5 temporary technical placement — same level, no connector\nConditional source envelopes; distant backgrounds exceed this view')
    ax.legend(fontsize=8,loc='upper left');fig.tight_layout()
    fig.savefig(output/'placement_diagnostic.png',dpi=140);fig.savefig(output/'placement_diagnostic.svg');plt.close(fig)
    print(json.dumps({'core_gap_m':gap,'road_gap_m':road_gap,'output':str(output)}))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);run(p.parse_args().output)
