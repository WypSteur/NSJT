"""Rebuild real canonical overlay to byte hashes without duplicate asset files."""
from pathlib import Path
import argparse,hashlib,json,os
import p40r_build as compiler
from p40_context import load,save,sha

def repeat(reference,terrain,environment,output):
    reference=Path(reference).resolve();output=Path(output).resolve()
    if output.exists():raise ValueError('Fresh overlay repeat receipt required')
    checks=[];original_bytes=Path.write_bytes;original_mkdir=Path.mkdir;original_save=compiler.save
    def compare(path,raw):
        relative=Path(path).relative_to(output);expected=reference/relative
        actual=hashlib.sha256(raw).hexdigest();pin=sha(expected)
        checks.append({'member':relative.as_posix(),'bytes':len(raw),'sha256':actual,'identical':actual==pin})
        if actual!=pin:raise ValueError('Repeated overlay differs: '+str(relative))
        return len(raw)
    def mkdir(path,*args,**kwargs):
        if Path(path).is_relative_to(output/'overlay'):return None
        return original_mkdir(path,*args,**kwargs)
    def json_sink(path,value):return compare(path,(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').replace('\n',os.linesep).encode('utf-8'))
    failure=None
    try:
        Path.write_bytes=compare;Path.mkdir=mkdir;compiler.save=json_sink
        compiler.build(output,terrain,environment)
    except Exception as error:failure=repr(error)
    finally:Path.write_bytes=original_bytes;Path.mkdir=original_mkdir;compiler.save=original_save
    output.mkdir(parents=True,exist_ok=True)
    expected_count=len(load(reference/'manifest.json')['files'])+6
    receipt={'schema':'nsjt-p40r-overlay-repeat-hash-sink/1','reference_manifest_sha256':sha(reference/'manifest.json'),'compiler_sha256':sha(compiler.__file__),'checks':checks,'failure':failure,'full_compilation_executed':True,'duplicate_asset_tree_written':False,'status':'Passed'if not failure and len(checks)==expected_count else'Failed'}
    save(output/'receipt.json',receipt)
    if receipt['status']!='Passed':raise ValueError('Overlay repeat Failed; preserve receipt '+str(failure))
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--terrain',type=Path,required=True);p.add_argument('--environment',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=repeat(a.reference,a.terrain,a.environment,a.output);print(json.dumps({'status':r['status'],'files':len(r['checks'])}))
