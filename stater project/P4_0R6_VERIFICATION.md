# P4.0R6 — Verification and remaining construction

**Complete candidate: Blocked. No standalone successor ZIP or runtime proposal.** Static component evidence does not establish BeamNG rendering, tire contact or numerical physical equivalence.

## Verified results

All evidence below is under `D:\NotSoJapanToge_Geodata\p40r6`.

| Actual scope | Result | Evidence |
|---|---|---|
| Related regression suite | **315 Passed**, no skips, 31.266 s reported by unittest; includes 30 R6 tests | `tests_final01/unittest.txt`, `result.json` |
| R5 final / retained-current preservation | 319 references rechecked; unchanged before the separately recorded additive status update | `independent01/r5_retention_recheck01.json`, final receipt |
| Sample1822 actual mesh | 1,332 new finite nondegenerate facets; max gradient 1.0000000000001195; original generated prefix exact | `interfaces12/geometry.npz`; independent `interfaces12_replay01.json` |
| Sample1822 boundary | **Failed**: 12 new unsupported edges, 153 displaced inherited exterior edges and three indexed T joints | `interfaces_audit01/boundary.json`; independent replay exactly reproduces all 695 classifications |
| Sample1822 physical contacts | 21 actual transverse prop crossings remain unqualified; retained overlap and 317 all-sheet road records retained | `interfaces_audit01/physical_contacts.json`, independent replay |
| Root141 on bounded joint05 | Actual closed planted contour; original collar bound preserved; bottom buried/top exposed; seven generated root vertices released | `independent01/joint05_finite_replay02.json` |
| Ordinary soil finite support caps | Passed on bounded joint05; max soil-minus-cap approximately -1.14e-13 m | Same; excludes separately tested 3D rims |
| Joint05 full ribbon ends | **Failed**: eight unsupported short end-chain edges; closed tree contour alone is insufficient | Same |
| Standing-shell functions | Six actual components / 46 pairs qualified by strict finite-section, true aggregate endpoint and source-corner policy | `independent01/joint05_curtain_strict_replay01.json`, `curtain_interior_crease_edges01.json` |
| Nine retained land witnesses | Passed bounded finite replay on joint05, uncertain source occluders omitted | `independent01/joint05_nine_witnesses01/report.json`; not final composed coverage |
| Composition safeguards | Conflicting XYZ, duplicate branch IDs, independent new-face deformation, retained-lineage loss and invalid finite collision claims rejected | R6 composition and independent adversarial tests |
| Independent final scope | Complete candidate remains Blocked; actual successes and failures separately bound | `independent01/final_scope_review02.json` |

## Last expanded-ribbon result

`joint12` reuses the saved fitted generated prefix, with exact input facet/collision checks and hash-bound provenance. It reconstructs the affected native/generated rim beyond the original six-face clipping. It does **not** export a final `geometry.npz` or success report: the unchanged minimum-area/nondegeneracy contract rejects a finite cut cell in parent 555175.

Independent measurements of its three distinct points:

- Twice area: **1.04843954950927e-13 m²**, below the retained 1e-12 m² export threshold.
- Edge lengths: approximately 1.43e-7, 7.48e-7 and 7.34e-7 m.
- All three points lie on the actual finite raw parent within 2.28e-13 m.

This is **nonzero subthreshold geometry**, not proof of a mathematically collapsed original mesh or a physical impossibility. Earlier trials include different serialization, duplicate-node and small-cell failures; none is silently promoted. `joint06` also overlapped a code edit while running and is not an execution-version binding. Its artifacts remain historical only.

The current conformance code uses actual finite source intersection linework; it no longer projects unlimited support planes across unrelated rim facets. It preserves existing vertices and checks parent coverage before constrained triangulation. Nevertheless, its per-parent construction has not established a complete valid expanded rim. The smallest remaining meshing decision is to construct a **shared finite 3D arrangement across neighboring generated rim parents**, retaining the actual source-contact polyline and exact retained anchors, then requalify edge incidence, finite support and physical contacts. This is a proposed construction, not a uniquely proven solution. Neither the threshold nor source geometry was altered to obtain a pass.

Raw construction and fit evidence remain in `joint12/unconformed_geometry.npz`, `unconformed_rim.json`, `unconformed_rim_contacts.json`, `fit.json` and `saved_fit_inputs.json`. Independent guard evidence is `independent01/joint12_guard_witness02.json`. The final phase receipt records the observed failure separately from the retained raw artifacts.

## What remains before a complete package

1. Select the complete finite semantic omitted-soil domain around sample1822, release its necessary generated controls, and construct its genuine active/generated boundary. Close the 27.198 m new unsupported rim and 163.967 m displaced inherited rim; conform the three T joints and resolve the two raised-prop interactions without making the props soil-height controls.
2. Complete and qualify the common root/infrastructure ribbon arrangement described above. Retain the already demonstrated root function, finite cap checks and standing-shell policy; they do not substitute for the missing boundary proof.
3. Compose only qualified branches and perform the actual combined source/Forest/vehicle, topology, meaningful accuracy and coverage checks. Then regenerate affected **generated** plants/parcels, verify registry/resources and deterministic compilation, and only then create a standalone experimental ZIP.

No arbitrary cliff, disabled `_soko` activation, substitute collision floor, source mutation, stage movement or road change is proposed. Optional artistic polishing does not explain this stop: the remaining gates are mandatory geometric/physical ownership gates. No artistic question is required for the verified local components.

## Reproducible checks

Run from the project directory using the existing isolated Python. Construction/audit outputs must use a **new** directory; do not overwrite any recorded path.

```powershell
$py = 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe'
& $py -B -m unittest discover -s tests -p 'test_p40*.py' -v
& $py -B -m unittest discover -s tests -p 'test_p40r6*.py' -v
& $py -B tools/p40r6_interfaces.py --help
& $py -B tools/p40r6_interfaces.py --audit 'D:\NotSoJapanToge_Geodata\p40r6\interfaces12\geometry.npz' --output 'D:\NotSoJapanToge_Geodata\p40r6\REVIEW_FRESH_SAMPLE_AUDIT'
```

The actual independent replay scripts and their code hashes are retained in `independent01`. The following command reproduces the **rejected expanded-ribbon construction**, not a runtime-ready build:

```powershell
& $py -B tools/p40r6_joint.py --resume-unconformed 'D:\NotSoJapanToge_Geodata\p40r6\joint10' --output 'D:\NotSoJapanToge_Geodata\p40r6\REVIEW_FRESH_JOINT'
```

Source archives, accepted packages, canonical registry, original Forest, Option B planes, frozen road and failed/successful evidence remain retained. Status files receive only a hash-recorded current prefix; their previous bodies are preserved. No final vegetation/parcels rebuild, complete composition, world ZIP, native proposal, staging, game start, profile change, installation edit, cleanup or P5 implementation took place.
