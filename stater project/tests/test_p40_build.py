"""Generated-only canonical binding/resource checks; no game or profile writes."""
from pathlib import Path
import sys,unittest,xml.etree.ElementTree as ET
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_build import Compiler,generated_binding,NS,BASE,BASE_SHA,sha,ndjson,terrain_dae
from p30_backend import dae_mesh

class BindingTests(unittest.TestCase):
    def test_world_anchored_uv_survives_independent_chunk_origins(self):
        chunks=[np.array([[12,3,2],[20,3,2],[12,11,3.]]),np.array([[20,3,2],[20,11,4],[12,11,3.]])]
        seen={}
        for i,v in enumerate(chunks):
            raw,origin=terrain_dae(v,[[0,1,2]],'M','chunk'+str(i));root=ET.fromstring(raw)
            uv=np.fromstring(root.find(".//{%s}float_array[@id='chunk%s-uv-array']"%(NS,i)).text,sep=' ').reshape(-1,2)
            self.assertTrue(np.array_equal(uv,v[:,:2]/8.))
            for p,u in zip(v,uv):
                key=tuple(p)
                if key in seen:self.assertTrue(np.array_equal(seen[key],u))
                seen[key]=u
    def test_native_records_are_independent_complete_lines(self):
        import json
        rows=[{'class':'SimGroup','nested':{'v':[1,2,3]}},{'type':'tree','pos':[1,2,3]}]
        raw=ndjson(rows)
        self.assertEqual([json.loads(line) for line in raw.splitlines()],rows)
        self.assertEqual(len(raw.splitlines()),2)
        with self.assertRaises(ValueError):ndjson([{'pos':[float('nan'),0,0]}])
    def test_generated_numeric_payload_and_default_namespace_preserved(self):
        raw=dae_mesh([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]],'OLD','test')
        result=generated_binding(raw,{'OLD':'NEW'})
        self.assertIn(b'<COLLADA xmlns=',result);self.assertNotIn(b'ns0:',result)
        a,b=ET.fromstring(raw),ET.fromstring(result)
        for tag in ('float_array','p'):
            self.assertEqual([e.text for e in a.iter('{'+NS+'}'+tag)],[e.text for e in b.iter('{'+NS+'}'+tag)])
        self.assertEqual(b.find('{%s}library_materials/{%s}material'%(NS,NS)).get('name'),'NEW')
    def test_unmapped_or_unexpected_generated_binding_rejected(self):
        raw=dae_mesh([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]],'OLD','test')
        with self.assertRaises(ValueError):generated_binding(raw,{'UNRELATED':'NEW'})
        with self.assertRaises(ValueError):generated_binding(raw.replace(b'<asset>',b'<asset unexpected="OLD">'),{'OLD':'NEW'})
    def test_canonical_append_keeps_accepted_registry(self):
        compiler=Compiler();old=compiler.registry.to_dict()
        compiler.material('testwhite',{'class':'Material','version':1.5,'Stages':[{'baseColorFactor':[1,1,1,1]}]})
        compiler.registry.validate()
        before={r['canonical_id']:r for r in old['resources']};after={r['canonical_id']:r for r in compiler.registry.to_dict()['resources']}
        self.assertTrue(all(after[k]==v for k,v in before.items()));self.assertEqual(len(after),len(before)+1)
    def test_actual_baseline_pin(self):self.assertEqual(sha(BASE),BASE_SHA)

if __name__=='__main__':unittest.main()
