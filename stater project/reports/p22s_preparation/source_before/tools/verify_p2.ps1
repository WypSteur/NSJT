# Preparation/geodata checks only. This script cannot launch BeamNG or stage mods.
# Cached geodata must exist. `fetch` is an explicit separate bounded network step.
python tools/p2_geodata.py run
if ($LASTEXITCODE -ne 0) { throw 'Geodata cached analysis failed' }
python tools/p2_verify.py
if ($LASTEXITCODE -ne 0) { throw 'P2 verification failed; inspect reports/p2/verification.json' }
