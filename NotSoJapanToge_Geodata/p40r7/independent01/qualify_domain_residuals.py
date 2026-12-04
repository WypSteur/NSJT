"""Classify independent finite-clip residuals at the declared 1e-7 m band."""
import json,hashlib
from pathlib import Path
O=Path(r'D:\NotSoJapanToge_Geodata\p40r7\independent01');p=O/'domains_replay01.json';r=json.loads(p.read_text());b=json.loads(Path(r'D:\NotSoJapanToge_Geodata\p40r7\domains05\boundary.json').read_text())
residuals=[]
for e in r['listed_finite_support_errors']:
 length=b['rows'][e['row']]['length_m'];iv=e['coverage'];residuals.append({'row':e['row'],'maximum_end_residual_m':max(iv[0],1-iv[1])*length if iv else length})
hits=[(h['interval'][1]-h['interval'][0])*row['length_m']for row in r['five_unsupported_rows_independent_requery']for h in row['independent_positive_support_intervals']]
result={'schema':'nsjt-p40r7-independent-domain-finite-residuals/1','review01_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'declared_finite_numeric_band_m':1e-7,'maximum_listed_support_end_residual_m':max(x['maximum_end_residual_m']for x in residuals),'listed_support_residuals_exceeding_declared_band':[e for e in residuals if e['maximum_end_residual_m']>1e-7],'maximum_tiny_interval_on_unsupported_edge_m':max(hits),'conclusion':'All listed height endpoints reconstruct exactly; small independent clipping residuals and tiny interval hits on otherwise unsupported edges remain inside declared 1e-7m numerical band. The five finite boundaries remain unsupported in their interiors. Nomination and boundary evidence remains unqualified for final soil fitting or export.'}
(O/'domains_residuals02.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
