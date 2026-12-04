# Art direction — user owned

## Locked design goals
- Production integration policy (P2.2): one independently authored, self-contained world built from canonicalized resources of the 12 immutable source stages. Original stages are asset repositories, not separate runtime level/controller systems. This technical policy does not approve a final stage layout or connector environment.
- Japanese atmosphere, not geographic 1:1 Japan.
- Stages are the hero driving experiences; leave their surfaces and route character untouched unless asked.
- Shorten or remove non-stage roads; highway-only and tunnels are acceptable where they improve flow.
- Invent valleys, villages and landscape to create believable transitions.
- Hard architecture: all 12 original stages and connecting environments inhabit one BeamNG level and continuous coordinate system, with uninterrupted physically connected roads. No map switching, mission changes, loading transitions, portals or region teleportation. Background streaming/LOD must operate inside that same loaded level. Temporary isolated fixtures are development tests only.
- Avoid repetitive procedural forests, random roadside object clutter, dead-end streets, implausible infrastructure and identical villages.

## Candidate region motifs, NOT approved designs
- Misty forested touge and mountain villages
- Agricultural valley with compact Japanese town
- Expressway, tunnels and mountain viaducts
- Lakeside parking / viewpoint as a social stop

## Decisions requiring user approval
- Master connectivity graph and gameplay loops
- Stage placement/orientation, relative distances and travel durations
- Art reference boards and reusable asset palette
- Town hierarchy and density
- Weather/time-of-day identity
- Default performance priorities (desktop, VR, traffic)

For each proposal, provide 2–3 options, constraints, tradeoffs and a reproducible preview.

**P3.2 clarification:** Stages may receive rigid XYZ translation and vertical yaw, preserving all source-local geometry, scale, slopes, banking and relative elevations. DEM data guide geography and mountain/valley sequence; generated terrain and distances may be adapted for gameplay. Final artistic stage placements remain user-owned; offline alternatives are not approval.

**P4.0 user direction (2026-12-01):** Preserve the existing stage transforms and frozen rural road. Generate a geographically inspired mountain departure → foothills → agricultural valley → rolling approach → mountain arrival landscape through CLI configuration. No third stage, route optimization, dense city/motorway, source deformation or extra source-instance exclusion. Prototype colors, parcels and vegetation densities are provisional design data, not final artistic acceptance. Full driver-view coverage and source-boundary continuity must be demonstrated; a fixed-width terrain buffer alone is not a completed valley.
