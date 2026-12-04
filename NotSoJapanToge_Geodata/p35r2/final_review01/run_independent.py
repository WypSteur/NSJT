from pathlib import Path
import importlib.util,sys,copy,json
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
old=module('independent_retained',Path(r'D:\NotSoJapanToge_Geodata\p35r2\independent_evidence01\review_successor.py'))
newtests=module('newtests',ROOT/'tests/test_p35r2_protocol.py')
old.OUT=OUT
original=old.fixture
def fixture(c):
    # Retained native P35RI source/world plus independent raw P35RR ray rows.
    # Only the post-precheck motion/views are an explicitly synthetic fixture.
    rows,_=original(c)
    prefix=[p for p in rows if p[1].get('kind') in ('context','object','material','forest_type','forest_witness','ray','precheck')]
    generated,images=newtests.fixture(c)
    tail=[p for p in generated if p[1].get('kind') not in ('context','object','material','forest_type','forest_witness','ray','precheck')]
    images=[{k:v for k,v in r.items() if k!='payload'} for r in images]
    return prefix+tail,images
old.fixture=fixture
if __name__=='__main__':old.run()
