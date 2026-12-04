# P4.0R — Source scenery and vegetation clearance

Status, 2026-12-02: **complete relevant offline screening performed; clearance acceptance Blocked**.

## Actual scope and method

`tools/p40r_clearance.py` screens all 2,354 retained source TSStatic consumers, all 69,337 original Forest instances, both Option B planes and the frozen physical road. Broad-phase bounds nominate actual transformed DAE facets for narrow-phase 3D intersection. No required source geometry was silently skipped; seed05 has zero unsupported consumers in this audit.

Forest transforms use native basis columns and separate scale. Contact height is measured along each original plant's local up, including tilted trees. A generic height above a root is not automatically canopy penetration. All supplied shape details and alpha-card geometry are conservative evidence, not proof of the native active LOD or opacity.

## Actual seed05 findings

85 consumers have screening observations: 59 scene objects, 24 original Forest instances, one plane and the physical deck. Of 20,451 attributed scene/Forest contact pairs, 17,160 are shared-boundary, 544 T contacts, 2,734 transverse interior candidates, one a positive-area coplanar overlap and 12 have unstable witnesses. These are **not 2,734 independently proven native defects**; adaptive tessellation changes pair counts.

Concrete unresolved examples include:

- Akina dedicated `colmesh-1`, source facet 13,279 / generated facet 86,316, around [−7623.600, 2053.904, 664.972] m: interior crossing about 287 m from the connector and 21.9 m from an original-road projection.
- Original `roadother_56`, facet 507 / generated facet 76,981: 0.544463 m² coplanar overlap.
- Original Forest instance 230: generated terrain reaches actual source card geometry about 4.07 m along original local up. Native alpha/LOD appearance remains Unknown.

Do not move originals. These need generated-only local fitting/trimming and explicit contact ownership, followed by a gap check. Strong source-qualified witnesses are retained in `clearance_seed05_strong_examples03`.

The closed physical deck includes sides and bottom: their intersection statistics must not be interpreted as road-top regression. Where adjacent generated terrain is present, 3,704 of 7,504 sampled top-edge points fit within 1.20 micrometres. The other 3,800 points lie outside generated ownership. This is not exact tire-ground/friction acceptance.

## New vegetation and local transitions

Initial 4,364 generated plants had zero actual intersections with original scenery, original Forest, planes or frozen road, and zero root-height failures. Terrain contact above roots still required attribution: 777 low, 501 middle and 47 upper dimension-relative records. These bins are review aids.

The 47 upper records share a short BushA alpha-card shape. A generated-only top-geometry filter removes 13 demonstrated buried placements; 4,351 raw placement rows remain exact ordered subsets. 34 earlier upper-contact cases remain Unknown rather than being called harmless. No original placement changes.

Final local collar geometry (bundle10, identical to independently reviewed09) has zero transverse/coplanar penetrations against full source scope, Forest or planes. This does not close its regional endcaps or prove native collision suitability.

Independent actual reports: `independent_qa_seed05_final02`, `independent_environment_qualified06_01`, `independent_road_collars09_01`, and `independent_overlay_qualified06_01`, beneath `D:/NotSoJapanToge_Geodata/p40r`. Ten clearance tests pass. No BeamNG query or native contact was performed.
