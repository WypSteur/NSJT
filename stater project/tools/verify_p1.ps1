# Run from the repository root. Uses existing Python packages; no game access.
python tools/p1_investigate.py '..\Initial D The Arcade Map Ports' --output reports/p1
if ($LASTEXITCODE -ne 0) { throw 'P1 geometry investigation failed' }
python tools/p1_dependencies.py '..\Initial D The Arcade Map Ports' --output reports/p1/dependencies.json
if ($LASTEXITCODE -ne 0) { throw 'P1 dependency investigation failed' }
python tools/p1_verify.py --repeat
if ($LASTEXITCODE -ne 0) { throw 'P1 verification failed; see reports/p1/verification.json' }
