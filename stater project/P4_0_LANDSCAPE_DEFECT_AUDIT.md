# P4.0 landscape defect audit

2026-12-01 — Observed pixels and offline geometric investigation; no new native session.

The ten frozen P3.5R2 screenshots support proceeding with landscape development. The user confirmed road support, both junctions, steering and braking, and attributed the parking accident to driving error. The historical automated result remains Stopped/Failed after Inser; the missing final capture and four planar views have not been fabricated or repaired.

`tools/p40_audit.py` generated `D:/NotSoJapanToge_Geodata/p40/audit01/defects.json`: 26 defect/positive-observation records across ten images. Each record retains image/log/world hashes, screenshot timing and nearest available vehicle telemetry. **No exact camera pose was recovered.** Vehicle position is contextual evidence, not the camera position or proof of the identity of a visible object.

| Classification | Evidence and disposition |
|---|---|
| Generated terrain coverage | First eight views show exposed finite edges, bare shoulders and sky/void beside the technical corridor. Actual regional coverage is now generated; complete driver-visible closure remains blocked. |
| Source-boundary integration | Floating-looking mountain edges require actual source-facet attribution. The source-qualified boundary review found 21 height conflicts; no source object was removed to conceal them. |
| Material appearance | Grey road and brown foundation are observed. Separate textured asphalt/paint and roadside visual layers are generated; native appearance remains Unknown. |
| Vegetation/environment | Generated rural area was sparse; the last two destination views demonstrate existing destination vegetation. New plant placements are separate from all original records. |
| Rendering/culling | Screenshot appearance alone does not distinguish finite geometry, LOD, culling or material behavior. Cause remains Unknown where attribution is ambiguous. |

Actual source context is in `D:/NotSoJapanToge_Geodata/p40/context01`: 391 selected ground/mountain/road consumers, 122,127 actual triangles and their boundaries. Selection uses source-qualified names followed by actual geometry; it is not a complete native visible-LOD interpretation. Other scenery remains a separate clearance gate.

Ten previews are retained in `D:/NotSoJapanToge_Geodata/p40/previews03`. They show actual generated/source geometry with illustrative colors. Driver views use declared approximate cameras; vegetation appears as root markers. The before/design composition is explicitly **not a matched native before/after**. Its improvement is a design preview, not visual acceptance.

No additional source-shell exclusion, native driving repetition, source modification or graphics-setting change occurred.
