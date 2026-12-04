# P4.0 road visual resources

2026-12-01 — Generated-only appearance layer; native appearance Unknown.

`tools/p40_road_visual.py` produced `D:/NotSoJapanToge_Geodata/p40/road_visual01`: 101 render-only static objects, 39,820 vertices, 53,972 triangles and two independent material definitions. **No collision triangles or texture payloads were added by this layer.** The accepted physical road DAE, collision selection, groundType `ASPHALT_OLD`, width, banking and both source junctions are unchanged and hash-checked.

Canonical asphalt color/normal/roughness DDS resources already present in the accepted library are referenced through their retained virtual texture names. Root compilation places generated definitions in independent canonical material identities; original-stage definitions are not edited. Numeric mesh/UV/topology text is preserved through the generated-only identity editor.

The asphalt finish follows all six crowned cross-section vertices, 6 mm above the frozen deck along its normal. Markings are 10 mm above it. Asphalt stops 5 m before each junction; paint stops 10 m before each junction. These deliberate source-transition setbacks avoid silently altering original materials. Road-relative UVs repeat at a declared 4 m design scale. Maximum independently checked surface-coordinate discrepancy, after accounting for the intended offset, is about 4.55e−13 m.

First-pass markings are 0.15 m white edges and provisional white 5 m dash / 5 m gap center markings only in the central 30–65% valley section. Left-hand rural-road context is a design assumption, not a legal passing designation. Retained reference URLs in the manifest include MLIT road-marking guidance, Kanto guidance and MAFF rural-road material. Source yellow center lines were not blindly copied. Final artistic acceptance remains open.

Independent QA retained in `D:/NotSoJapanToge_Geodata/p40/independent_road_visual_qa01/result.json` passes 321 checks on actual DAE positions, UVs, normals, scene matrices, materials, texture closure, collision absence and physical-resource hashes.

Depth fighting, native texture scale, real draw binding and visual junction transitions remain Unknown. A surface-only layer is not evidence of physical contact. No road groundmodel or original-stage texture payload changed. No roadside guardrails, signs, utility poles or access tracks were arbitrarily placed; suitable asset/context qualification remains a later bounded detail pass.
