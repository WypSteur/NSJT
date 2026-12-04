from pathlib import Path
p=Path(r'D:\NotSoJapanToge_Geodata\p40r6\independent01\review_joint05.py');s=p.read_text();s=s.replace("p=DATA/'p40r6/joint05';out=DATA/'p40r6/independent01/joint05_finite_replay02.json';", "name=sys.argv[1]if len(sys.argv)>1 else'joint05';p=DATA/'p40r6'/name;out=DATA/'p40r6/independent01'/(name+'_finite_replay03.json');")
s=s.replace("if not a['collision_enabled'][j] or j in set(rimids)","if not a['collision_enabled'][j] or j in set(rimids)")
p.write_text(s)
