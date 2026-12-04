# Independent P2.4 source/tree review

Verified by independent static comparison, 2026-11-13. Native compatibility remains Unknown. This review writes only this ignored QA directory; no game, installation, profile, source archive, build payload, production tool or shared test was modified by the reviewer.

The reviewed `build/p24_akina/release01` is an explicitly blocked engineering tree. It is **not a complete-stage runtime candidate**, and no stageable ZIP exists. No high-severity preservation defect was found in the reviewed emitted data. This is not approval to stage or launch.

`python reports/p24_independent_qa/review_build.py` passed **27/27 independent comparisons**. The checker imports no project converter/compiler. It independently reads the immutable archive, generated files and ledgers using Python standard-library XML/JSON/ZIP parsing:

- Every one of the 744 DAEs retains all bytes outside declared identity/image-URI spans. An independent full parsed-tree check restricts differences to the seven approved material identity/reference attributes and explicit image URI text. Numeric text, topology, geometry/LOD nodes and transforms are unchanged. Generated local references resolve and IDs are unique.
- All 1,047 scene records survive; non-reference fields, omitted positions and original collision fields/omissions match. Collision totals remain 350 Visible Mesh Final, 657 None and one omitted. Generated scene data has no original Akina level-path dependency.
- All 44,024 forest placements preserve positions, rotations, scales, ctxid and every non-type field, with all 20 forest definitions retaining physical and wind fields. The terrain binary is byte-identical.
- All 1,058 source file entries plus directory entries have one disposition. Media/terrain payloads are byte-identical, declared resolved material edges point to the correct original VFS payloads, and packaged resolved edges exist.
- Persistent P2.3 seed source/resource identities remain unchanged. Canonical material aliases share identical generated definitions; actual active definition names/mapTo values are unique.
- The tree hashes match its manifest; identity placement and zero original-ZIP runtime dependencies are recorded. One project controller replaces execution of foreign source controller code.

The initial QA material-count assertion incorrectly treated source aliases as duplicate active definitions. Its raw result is preserved in `initial_alias_count_assertion.json`. Actual equivalent tree-material and tire/decal aliases share canonical output definitions, as permitted. The corrected checker counts actual emitted definitions and verifies every alias payload agrees.

Independent module tests were also run before integrated output appeared:

```powershell
python -m unittest discover -s tests -p test_p24_*.py -v
```

That invocation passed 35 tests in 31.294 seconds, covering the controller, DAE, scene and forest/terrain modules. Root asset/build tests were added afterward; their final suite result must be reported separately by the coordinator.

The engineering tree has seven blocker records representing five unique unresolved contracts: the satellite DAE's external authoring PNG, unresolved cloud clone provenance, missing `cubemap_ckmorning` declaration, unverified Airplanes FMOD event, and duplicate ASPHALT TerrainMaterial lookup with a missing stale diffuse path. Cloud/FMOD uncertainties appear in both scene and installed-dependency reports. The satellite's canonical material DDS is present; it must not be described as a missing material texture. Terrain definitions remain explicitly deferred rather than selecting a source winner. Dynamic controller operations remain separately disabled and not equivalent.

No native all-stage import, forest discovery, terrain contact, effective forest/terrain material binding, controller equivalence, performance or exact tire physics has been demonstrated. Existing small road tests do not establish those results. Complete-stage packaging/staging must remain blocked until required contracts have supported dispositions and the separate runtime authorization gate is satisfied.
