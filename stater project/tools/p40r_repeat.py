"""Repeat real terrain construction into a hash sink, avoiding a duplicate tree.

All numerical construction and compression execute again. Only output writes
are replaced by byte-hash comparisons with the retained engineering artifact.
Build duration is measured, not required to be deterministic.
"""
from pathlib import Path
import argparse,io,hashlib,json,os
import p40r_terrain as terrain
from p40_context import DATA,load,save,sha

def repeat(reference,output):
    reference=Path(reference);output=Path(output)
    if output.exists():raise ValueError('Fresh repeat receipt directory required')
    m=load(reference/'manifest.json');checks=[];durations=[]
    save_json=terrain.save;save_npz=terrain.np.savez_compressed
    def encoded(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').replace('\n',os.linesep).encode('utf-8')
    def compare(path,raw):
        p=reference/Path(path).name;actual=hashlib.sha256(raw).hexdigest();expected=sha(p)
        checks.append({'file':p.name,'expected_sha256':expected,'repeat_sha256':actual,'bytes':len(raw),'identical':actual==expected})
        if actual!=expected:raise ValueError('Repeat construction differs: '+p.name)
    def json_sink(path,value):
        if Path(path).name=='build_metrics.json':durations.append(value);return
        compare(path,encoded(value))
    def npz_sink(path,*args,**kwargs):
        buffer=io.BytesIO();save_npz(buffer,*args,**kwargs);compare(path,buffer.getvalue())
    # p40_context.save uses exactly the deterministic JSON representation below.
    # Verify the encoding contract before replacing output writes.
    probe=reference/'manifest.json';expected=encoded(m)
    if probe.read_bytes()!=expected:raise ValueError('Unrecognized deterministic JSON encoding')
    terrain.save=json_sink;terrain.np.savez_compressed=npz_sink
    failure=None
    try:
        terrain.generate(output,DATA/'p40/context01/context.json',DATA/'p40r/boundaries07/upper_exterior_constraints.npz',DATA/'p40r/visibility_seed03/adaptivecoverage.geojson',m['config'])
    except Exception as error:failure=repr(error)
    finally:terrain.save=save_json;terrain.np.savez_compressed=save_npz
    output.mkdir(parents=True,exist_ok=True)
    expected_files={p.name for p in reference.iterdir()if p.is_file()and p.name!='build_metrics.json'}
    receipt={'schema':'nsjt-p40r-full-repeat-hash-sink/1','reference':str(reference),'reference_manifest_sha256':sha(reference/'manifest.json'),'generator_sha256':sha(terrain.__file__),'checks':checks,'measured_repeat_duration':durations,'failure':failure,'full_numerical_reconstruction':True,'duplicate_geometry_tree_written':False,'status':'Passed'if not failure and {r['file']for r in checks}==expected_files and len(checks)==len(expected_files) else'Failed'}
    save(output/'receipt.json',receipt)
    if receipt['status']!='Passed':raise ValueError('Repeat failed; preserve receipt: '+str(failure))
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(repeat(a.reference,a.output)))
