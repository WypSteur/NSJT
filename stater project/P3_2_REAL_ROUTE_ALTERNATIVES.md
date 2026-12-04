# P3.2 actual rural itinerary alternatives

**Verified:** three materially different directed paths exist in the retained OSM graph between actual road access nodes near the proposed source lower-terminal matches. Graph construction retains shared node IDs, direction, layer, bridge/tunnel and access tags. No invented straight-line links, summit waypoints or geometric-crossing junctions were added. Motorways/trunks and non-car/restricted/unsupported conditional ways are excluded. Turn-restriction relations are not modeled, so legal/complete drivable itineraries remain unverified.

| Candidate | Full OSM edge length | Forest + agriculture zoning | Built-up zoning | Bridge ways / tunnel ways | Ground grade P95 / sampled peak | Sampled minimum radius |
|---|---:|---:|---:|---:|---:|---:|
| `haruna_akagi_1` | 30.190 km | 68.35% | 27.44% | 11 / 0 | 14.20% / 47.23% | 10.76 m |
| `haruna_akagi_2` | 38.132 km | 54.35% | 34.12% | 12 / 1 | 12.02% / 50.88% | 12.96 m |
| `haruna_akagi_3` | 32.636 km | 70.39% | 25.48% | 8 / 0 | 13.94% / 35.40% | 12.52 m |

**Important measurement limits:** heights are nearest GSI **ground** samples at 25 m road-chainage, not surveyed road decks or tunnel levels. Curvature is discrete Menger curvature on a cornered OSM polyline. These peaks do not establish the real roads' true gradients or engineered corner radii. They do establish that blindly extruding these samples fails the proposed rural-road screen. Width, full-width obstruction clearance, water crossings and exact original-stage seam alignment remain Unknown.

`real_routes.json` retains every ordered node, directed edge, OSM way ID, road-class sequence, bridge/tunnel tag, local/geographic sample and parent hash. Pairwise shared physical segment fractions are below 20% (direction-normalized overlap matrix retained); these are genuinely distinct routes. Typical classes are unclassified/tertiary/secondary with some primary and residential sections; none is an entirely rural blank corridor.

`tools/p32_compare.py` implements explicitly subjective design proxies: curve variety 15%, straight/curve rhythm 10%, land-use variety 10%, rural context 30%, non-built-up context 25%, relief variety 10%. Scores are approximately 77.37 / 72.34 / 79.46. **Proposed context priority: candidate 3, then 1, then 2.** This guides further corridor study, not a final artistic selection or objective driving-enjoyment measurement. Readability, actual comfort and native driving flow are Unknown. All hard geometry failures override all scores; no full engineered route is selected.

Resampling loss is measured rather than hidden: original projected polyline lengths 30.210/38.133/32.644 km become 29.999/37.815/32.280 km when joined through 25 m samples; Hausdorff differences are ~8.60/9.22/10.49 m. Do not use these coarsened whole-route lines as exact lane or source seam geometry. Spherical OSM edge distances and projected polyline distances are separately labeled.

Actual outputs: `reports/p32_routes01/final02/real_routes.json`, `real_routes_and_profiles.png`, `reports/p32_routes01/comparison01.json`. The generated rural component comes from candidate 1 because its longest eligible measured rural run passed the local sampling screen; that is a technical component-selection rule, not approval of the whole candidate-1 layout.
