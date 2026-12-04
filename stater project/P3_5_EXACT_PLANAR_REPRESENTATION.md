# P3.5 — Exact finite planar alternative

2026-11-26. **Experimental offline resources only. Active source-representation adoption is not approved. No native launch or staging has occurred.** This does not modify the accepted P3.1S package or original TerrainBlocks.

`tools/p35_planar.py` produces `D:\NotSoJapanToge_Geodata\p35\planar01`. Its four small resource files are two project-authored COLLADA planes and two separately registered mesh Materials. The folder also contains `manifest.json`, `registry.json`, `geometry_equivalence.json` and `proposed_scene.json`. No complete canonical library or texture payload is copied. All 1,975 entries and source aliases from P3.3's `resources_landscape01/registry.json` remain unchanged; four proposed resources are appended, giving 1,979 resources.

## Observed source and native extent

Both source terrain binaries decode as version9, grid256, 65,536 constant height samples, one layer0 and material ASPHALT. Both original source binaries have SHA-256 `cec7446f08428f7dd5fb1bb06ccbfe4d0630c104f7e757ab3b519cef80a11104`. Both source objects specify squareSize14, maxHeight0, positionXY `[-752.116699,3202.08301]`, and the authored matrix:

```text
0.999999881  0            0
0            0.999999821  0
0            0            0.999999881
```

Akina's source Z is0; Akagi's source Z is−155. The near-identity factors are preserved exactly; they are not orthonormalized or rounded to1.

The interval convention is resolved against the four actual P3.4 native `getWorldBox` readings in frozen `recovery_diagnostic01/observations.local.json`. Extents are approximately `[3584,3584,0]`m. With the authored diagonal factors, the256×14 prediction agrees within0.003m, while255×14=3570m misses by approximately14m. The alternative therefore spans `[0,3584]×[0,3584]` in the untransformed grid domain. This establishes the native-reported finite bounds, **not** reliable source-terrain collision or renderer coverage; P3.4's collision controls remained nondiscriminating.

An earlier P3.3 clearance proxy used3570m. Its result is not inherited for the expanded footprint. The separate P3.5 role audit must inspect the full3584m plane and any new scenery/forest/road overlap. No old manifest or clearance result is rewritten.

## Geometry and transforms

Four source-grid corners are multiplied by the exact authored source basis and serialized with17 significant digits into a DAE. Two triangles `[0,1,2]` and `[0,2,3]` cover the complete convex finite plane, with four outer edges and one internal shared diagonal. The normal is upward. This is an open finite surface, **not** an extruded slab with invented thickness, a closed volume or a hidden generic floor.

The generated scene retains scale `[1,1,1]`. Its position is the exact P3.3 rigid transform of the original TerrainBlock position. Its basis is the same selected stage yaw used by all other stage objects. The original authored TerrainBlock basis is already baked into the generated local vertices. This avoids applying that basis twice. No pitch, roll, regrading or independent terrain relocation is introduced.

| Stage | P3.3 stage translationXYZ(m) | Yaw(degrees) | Generated surfaceZ(m) |
|---|---|---:|---:|
| Akina | `[-9440.535050117756,49.0582584380536,0]` | −0.2147142705823267 |0 |
| Akagi | `[-1937.9754357450165,2682.166562877188,688.008350025001]` | −0.7209316360563326 |533.008350025001 |

The serialized scene convention follows frozen P3.3's row-major transform mathematics. Its native registration/orientation remains an acceptance question; the exact offline calculation is not substituted for engine evidence.

DAEs use the accepted project-generated default COLLADA namespace, meter units, Z_UP, explicit normals and UVs, and positive detail names ending `_surface1000`. Proposed TSStatic collision is explicitly `Visible Mesh Final`, render enabled, decalTypeNone. Native loading, collision sidedness/edge contact and wheel support require a separately approved test. Original TerrainBlock files and canonical terrain Materials remain available byte-for-byte; the candidate does not activate a competing TerrainBlock at the same position.

## Material and physical disposition

Canonical Akina TerrainMaterial uses internalNameASPHALT and texture `c823a725…ceec0.dds`. Akagi's accepted canonical terrain derivative uses internalName `NSJT_TERRAIN_MATERIAL_c2231125…fa654b` and texture `87c4ed33…6e55.dds`. Actual native P3.4 material pointers corroborate these definitions. Both groundmodelName fields areASPHALT. Their two canonical DDS references each contain516 bytes and have the same payload SHA-256 `e25371ff5c356eba09046e1646e2449c22051c7f4f449db6b4cac4efe4dd795c`; this proposal preserves their existing separate registry identities rather than reinterpreting their equivalence.

The candidate Materials map those exact canonical DDS paths into `Stages[0].baseColorMap`, with groundTypeASPHALT, roughnessFactor1 and metallicFactor0. These last shader values are explicit project-authored candidate settings. They are not inferred original TerrainMaterial shader defaults. Typed registry dependencies link each mesh → candidate Material → existing texture.

The source definitions omit diffuseSize. Terrain-specific native projection, shader blending and effective default tiling are not established by the flat uniform material observations. The candidate has explicit one0..1 UV repeat over the finite source plane. **Visual, projection, shader and complete material equivalence are Unknown.** There is no diagnostic red/blue coloring. A matching ground association does not establish the engine's exact wheel-ground selection or friction coefficients.

TSStatic does not provide TerrainBlock's `getHeight`/layer query interface. The source-wide role audit must identify actual consumers. If a required preserved source behavior depends on those APIs and no supported adapter preserves it, active replacement remains blocked. Mere geometric correspondence does not settle this contract.

## Integration contract and approval

The manifest schema is `nsjt-p35-planar/1`:

- `files`: virtual path → relative payload path, SHA-256 and byte count; only the four generated resources.
- `stages`: exact source record, source/canonical terrain payload provenance, selected rigid stage transform, proposed scene record, material mapping, canonical mesh/material IDs and geometric verification.
- `dependencies`: exact canonical DDS paths/hashes supplied by the immutable accepted package.
- `inputs`: hashes of the accepted package, original Akina/Akagi ZIPs, exact selected placements, frozen native observations and inherited registry.
- `active_adoption_approved:false`, `native_ready:false`; representation, native acceptance and role-audit blockers remain explicit.

The integrated compiler may consume this as a clearly labelled experimental scene overlay. It must retain dispositions for the original TerrainBlocks and not promote the substitution into an accepted runtime release. The user must explicitly approve active alternative representation; any native start/staging needs its own exact fresh scope.

Reproduction from the repository (use a **fresh** ignored output path):

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools\p35_planar.py --output 'D:\NotSoJapanToge_Geodata\p35\planar_repeat01'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35_planar.py -v
```

The generator rejects an existing output directory, changed fixed inputs, ambiguous canonical material/texture mapping, nonconstant/multilayer/nonzero-maxHeight terrain, unsupported source tilt/scale, and missing/contradictory native extent evidence. No source archives are runtime dependencies. No source/canonical data, previous evidence, profile or installation files are changed.
