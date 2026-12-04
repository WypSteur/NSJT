# Quality and reliability gates

| Gate | Automated? | Evidence required |
|---|---|---|
| Static source inventory | Yes | ZIP metadata report, categorized resources and potential conflicts |
| Generator determinism | Yes | Re-run produces identical hash for same seed + catalog |
| Scene schema / missing references | Mostly | Parser report and explicit known unsupported formats |
| Road topology | Mostly | connected graph; no gaps at junctions within validated tolerance |
| Road geometry | Partially | samples of grade, curve radius, surface width, crossfall and mesh intersections |
| Collision / ground model | In-engine | test drive, wheels/vehicle contact, no phantom barriers |
| Visual coherence | User review | fixed-seed screenshots with camera positions and human decision |
| Rendering/performance | In-engine | hardware, game version, preset, traffic, repeatable camera route, median/1% low or frametimes, VRAM, load time |
| License clearance | Human + metadata | source, author, proof, allowed actions and asset categories |

Never use fabricated FPS or accepted/unmeasured thresholds. Establish a reproducible baseline on the actual machine in P2. Treat automated screenshot grading as assistance, not the user's artistic decision.
