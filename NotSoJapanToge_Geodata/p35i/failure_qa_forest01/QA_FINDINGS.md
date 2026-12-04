# Independent forest alignment QA — P35I failed session

Status: read-only investigation. No source, accepted asset, package, runtime profile or frozen session was modified. Outputs here are new analysis metadata only.

## Verified serialized coverage

Compared all 44,024 Akina and 25,313 Akagi forest placements, source ZIP records versus the actual P35I release01 ZIP. Every generated position equals the declared mathematical rigid transform `R_yaw @ source_pos + translation` with maximum absolute error 0 in this Python calculation. Scale and ctxid are retained. All generated matrices also match the builder's declared row-major formula exactly; that formula agreement is **not native forest-orientation validation**.

## Observed native road frame near Akina Parking

The frozen game log contains actual TSStatic transform columns. Three road consumers near the spawn have a positive native XY yaw of approximately +0.214714 degrees, whereas the declared intended rigid placement is -0.214714 degrees. Their submitted serialized matrices are interpreted by the engine as the transposed basis relative to the builder's mathematical expectation.

Using original road DAE triangles (full active COLLADA instance transforms), source scene settings, actual native positions/scales/bases and no mesh modification, native-versus-intended road vertex displacements reach:

- road55 / p24_akina_47bdd331ab0d8d8454b3: 20.4630918 m.
- road56 / p24_akina_edd0e7ce7481b533fd79: 20.5156984 m.
- road57 / p24_akina_844533d8cc3ba8de9c73: 21.1617187 m.

These maxima concern each selected road object, not only the precise screenshot point.

## Quantified relation to forest positions

Within 60m XY of the expected Akina Parking spawn (-7634.1675365, 2028.5471240, 665.180603), 865 source vegetation origins are present. Projecting each origin vertically into the nearby road triangle sets:

- 17 origins project into the **observed native road** with road height within 3m of the vegetation origin.
- 0 project into the **intended rigid original-road** surface under the same criteria.
- Two of the 17 are Japonica tree origins; others include plants/bushes. These are not 17 visually identified tree trunks.

Example: source `sm_akina_dry_japonica_100_32eb7c50_378d2010.forest4.json`, zero-based instance738, world origin (-7648.8099717, 2025.7152560, 665.853394). It projects onto native road Z665.3657669 and has no intended-road XY triangle hit. It is 14.9137649m XY from the expected spawn.

The 3m vertical criterion is an explicit diagnostic filter, not a road tolerance or proof of plant collision. This analysis uses placement origins, not complete branch/trunk geometry. Native per-item forest positions/bases were not captured. Therefore the exact screenshot tree is not conclusively identified, and equivalence to original visual intrusion remains Unknown.

## Engineering conclusion

A concrete road/forest coordinate-frame discrepancy exists and is sufficient to explain vegetation appearing in the road in this imported view. There is no basis to delete, hide or move source trees individually. Correct and regression-test the generated scene matrix convention first; preserve every source forest placement. Forest JSON rotation encoding must be considered separately rather than assumed proven by TSStatic observations. A future bounded native check should inspect representative individual forest item transforms if supported and compare local source-relative landmarks before driving.

Reproduction: execute `analyze.py` with the existing isolated GIS Python. Inputs are read-only; output `analysis.json` and `summary.json` are local diagnostic metadata. The script uses three observed native road consumers and source road family definitions, not an inferred terrain floor.
