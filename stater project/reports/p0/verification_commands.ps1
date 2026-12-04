# Run from the project root. These commands write report metadata only.
# The original before manifest is historical; do not overwrite it on a rerun.
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Existing test suite failed' }
python tools/audit_map_archives.py '..\Initial D The Arcade Map Ports' --output reports/p0/map_inventory.json
if ($LASTEXITCODE -ne 0) { throw 'Archive inventory failed' }
python reports/p0/inspect_text_metadata.py '..\Initial D The Arcade Map Ports' --output reports/p0/text_metadata.json
if ($LASTEXITCODE -ne 0) { throw 'Supplemental inspection failed' }
python reports/p0/verify_p0.py
if ($LASTEXITCODE -ne 0) { throw 'P0 verification failed; inspect reports/p0/verification.json' }
