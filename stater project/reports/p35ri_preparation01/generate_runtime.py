"""Version successor native gates from the retained reviewed procedure.

Only writes NEW source files. Never executes the PowerShell game wrapper.
"""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
tools=ROOT/'tools'
runtime=(tools/'p35i_runtime.py').read_text()
for a,b in [('p35i_runtime','p35ri_runtime'),('p35i_native','p35ri_native'),('p35i_collect','p35ri_collect'),
            ('nsjtP35Integrated','nsjtP35RIntegrated'),('test_p35i_runtime','test_p35ri_runtime')]:
    runtime=runtime.replace(a,b)
runtime=runtime.replace("p35i\\release01","p35r\\integrated01")
runtime=runtime.replace('rural_integrated01','rural_recovered01')
runtime=runtime.replace("CONTRACT=BUILD/'runtime_contract.json'","CONTRACT=BUILD/'diagnostic_contract.json'")
runtime=runtime.replace("p35i\\qa01\\runtime_review.json","p35r\\integrated_runtime_qa01\\runtime_review.json")
runtime=runtime.replace('nsjt-p35i-runtime/1','nsjt-p35ri-runtime/2')
runtime=runtime.replace("p34_terrain02\\session_diagnostic01\\protected_after.local.json",
                        "p35r_forest02\\session_witness01\\protected_after.local.json")
runtime=runtime.replace('frozen_p34_evidence','frozen_native_reference')
runtime=runtime.replace("frozen=fingerprints([f for f in historical_root.rglob('*') if f.is_file()])",
    "frozen=fingerprints([f for f in historical_root.rglob('*') if f.is_file()])\n"
    "    frozen += load(Path(r'D:\\NotSoJapanToge_Geodata\\p35i\\failure_review01\\frozen_session_before.local.json'))\n"
    "    frozen += fingerprints([Path(r'D:\\NotSoJapanToge_Runtime\\forest_rotation01\\current\\mods\\nsjt_p35r_forest.zip')])")
runtime=runtime.replace("'p31_native_health.py')", "'p31_native_health.py','p35ri_build.py','p35ri_contract.py','p35r_forest_native.py')")
runtime=runtime.replace('One complete rigidly placed Akina+Akagi world, experimental finite terrain meshes, frozen P33 rural road/landscape; continuous human driving and bounded camera-only observations',
    'Corrected complete rigid Akina+Akagi world, native-verified scene and Forest columns, experimental finite terrain meshes, frozen P33 7.5km rural road/landscape; source-proof precheck and continuous driving plus bounded camera-only views')
wrapper=(tools/'p35i_native.ps1').read_text()
for a,b in [('p35i_runtime','p35ri_runtime'),('p35i_native','p35ri_native'),('nsjtP35Integrated','nsjtP35RIntegrated'),
            ('P35I_','P35RI_'),('P3.5 Integrated Rural Test','P3.5R Corrected Integrated Rural Test')]:
    wrapper=wrapper.replace(a,b)
for path,value in [(tools/'p35ri_runtime.py',runtime),(tools/'p35ri_native.ps1',wrapper)]:
    if path.exists():raise ValueError('Preserve existing successor source')
    path.write_text(value,encoding='utf-8')
print('New runtime/helper wrapper source written; nothing executed or staged.')
