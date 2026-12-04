# P4.0R2 ownership engineering continuation

Only the new ownership module, its tests and fresh private outputs were written. No source/canonical stage mesh, Forest placement, physical road, stage transform or old report was modified. No package staging or game launch occurred.

## Output contract

`unified_geometry.npz` contains vertices, triangles, owners, roles and parent_triangle. Existing regional chunk owner IDs remain stable. Actual updated triangle ranges are in ownership_manifest.json; one appended owner contains the qualified collars. Role0 refers to the original regional surface; role1 refers to immutable accepted collar PL surfaces. In the first carved artifact role2 marks genuinely modified seam-control geometry and is explicitly UNQUALIFIED, never a shortcut for the failed old interpolation screen.

## Actual integrated carve

ownership04:493386faces,2392exactsharedregional/collaredges,0unintended interiorfreeedges and0nonmanifold edges in ownership03 same geometric predecessor. 11050.834m2 of regional terrain removed beneath actual collars;475729original parent triangles unaffected. However, the one-ring height change reaches74.5328m and cannot be accepted as a landscape transition.

Finite bands80/160/320m were actually generated and rejected:22sameXYsource/collar controls have incompatible heights; the best selected attempt still reaches89.999996degrees. finite_transition01 is a rejected engineering witness, not an active candidate.

## Two-sheet alternative

layered_ownership03 retains both genuinely above/below projected surfaces rather than treating XY as solid. It modifies no original parent plane except measured floating point welding:maximum regional vertical residual0.000274712m on nearly vertical old generated facets, collar4.45e-9m. It carves94.130866m2 in189actual crossing polygon regions from43regional parents, preserving14429above/69509below overlap pairs. Actual mesh543626faces, under the retained600000face engineering cap.

This alternative is NOT accepted:197explicit layer junction edges remain independently unqualified (196with1regional+2collarfaces,1with2regional+2collarfaces). Near-coincident retained sheets reach1.01e-7m separation and must not be falsely called collision-safe. New free-edge/source-layer dispositions and full source/vehicle clearance remain open.

## Historical point1822 and crossing02

The exact21sample revisit against ownership04 preserves18matches, two lower-source cliff branch discrepancies and the original3.329753m near-road discrepancy.

The bounded source-plane patch search radii0.5/1/2/4/8m actually modifies generated vertices only. Radii2/4/8m reduce the original sample residual to45/29/27mm, but triangles remain steeper than88degrees. Every attempt is RejectedSourcePatch. The source facet plane is explicit generated extrapolation beyond its original boundary; it is not measured DEM.

A fresh crossing02search performs77first-source-contact candidates in a4m road interval.76lack a first source contact at every row; one exceeds the declared45degree generated landscape profile. No arbitrary wall or original-road/source modification was emitted. This bounded failure does not prove every possible multi-surface design impossible.

## Verification

11 tests pass with `python -B -m unittest discover -s tests -p test_p40r2_ownership.py -v`. Independent actual-artifact QA is being coordinated by the parent agent. Complete world closure/native readiness remains Blocked pending real geometry/physical gates; these artifacts do not justify launching the game.
