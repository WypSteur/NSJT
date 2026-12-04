# P2.5R — closed observation and user visual direction

2026-11-17. The combined level loaded and exited normally. The prescribed diagnostic capture protocol was incomplete. These are separate results; the frozen failed collection gate is not relabelled Passed.

## Preserved native session

The human-operated Observation used `BeamNG_P25R/visual01`, the pinned 0.40.5 executable, Bin64 working directory, default D3D12 and unchanged suppression flags. Launch was at 19:27:07.9512145 UTC; process 67336 exited 0 at 19:44:44.1573079 UTC. The canonical mission was `/levels/not_so_japan_toge/main.level.json`.

Evidence remains unchanged in `reports/p25r_runtime01/session_observation01`. Its frozen log SHA-256 is `aa6ba2f6663f9b98d3aaf7b68927e6f7f09c380454d2527b656b98949121c467`.

| Question | Status and evidence |
|---|---|
| Native level load and normal exit | **Verified:** canonical mission loaded; exit 0. |
| Empty Akagi cloud-group packaging error | **Verified within this run:** the retained group exists in the native precheck; the previous missing child `items.level.json` error is absent from the full frozen log. No duplicate global clouds were restored. |
| Shape import failure / NoMesh | **Verified log check:** no corresponding failure in this run. This is not exhaustive visual acceptance of every asset. |
| Read-only precheck | **Observed:** one `precheck`, marker `P25R_PRECHECK_PASSED`; one Forest, two TerrainBlocks, cloud group and all eleven investigated candidates found. |
| Requested camera-labelled captures and final marker | **Not completed:** only `precheck` was recorded; no four view-labelled observations or `P25R_CAPTURE_COMPLETE`. |
| Native wrapper screenshots | **Observed:** zero collected files. Four later user-supplied images are retained separately, not inserted into the consumed session. |
| Integrity | **Verified:** the frozen collection and fresh independent review agree; thirteen archives, 39 installed records, 17,774 retained files, 21 toolchain files, seven preparation records and the 66-file protected baseline match. |

The wrapper's two failures are exactly `Diagnostic assertions/capture incomplete` and `Unexpected diagnostic sequence`. It reports no collection exception or process crash. Later commands were rejected by `Consumed session; no retry` before another launch. No session directory, approval budget, frozen diagnostic or verdict was reset to make a retry possible. Both runtime authorizations are consumed.

## Supplied images and visual limits

The four images were copied byte-for-byte from the user's Temp attachments into `reports/p25r_observation_review01/user_screenshots`. `user_screenshots.local.json` records original path, copy, SHA-256, size and provenance. Their camera positions and exact log-time correlation are Unknown. They are valid user-supplied visual evidence, not automatically generated native captures.

1. `map_overview.png`: multiple very large forest-textured circular bands around the two regions are **Observed**.
2. `forest_close.png`: local vegetation and a dense textured background are **Observed**. This still frame does not establish individual draw identity or flicker.
3. `road_utility_pole.png`: a utility pole close to or intruding into the roadway is **Observed**. The importer adds no electrical-pole instance; exact source object identity remains Unknown without a corresponding native object/camera selection. No pole correction is made.
4. `distant_planes_3d.png`: large textured surfaces and exposed void are **Observed in an ordinary 3D scene view**, so the reported background problem is not confined to map mode. The image alone does not identify every contributing object.

The retained analytical/source investigation identifies four distant-view shell instances per region, with distinct radial scales. Native precheck confirms all eight are present and `hidden=false`, while `collisionType=None` and serialized `isRenderEnabled=false` remain source-equivalent. The two separate satellite consumers are `hidden=true`; the native map-border visibility field reads 0. These facts strongly support the shell correlation. They do not prove a one-to-one draw identity for each of the six apparent bands, nor explain why three of four authored shells are distinguishable per region.

Local forest billboard scenery, including source `kakiwari` assets, is a separate family. In particular, the close forest wall cannot be uniquely assigned from this screenshot. Removing eight distant shell instances is not a promise to eliminate every flat vegetation surface, exposed edge or void; retained local scenery is not broadened into the exclusion list.

## Artistic decision and bounded follow-up

The user now directs that these distant background planes should not be displayed in early generated versions, while keeping their geometry, textures and provenance for later design. This supersedes the earlier no-visibility-change boundary **for the identified distant-view shell family only**.

The resulting policy removes eight noncolliding shell instances from a new generated active scene. It does not alter the original archives, DAE geometry, material definitions, textures, road objects, collision meshes, terrain, forest placements or existing releases. Exact excluded serialized records and source dispositions remain recoverable. See `P2_5R_BACKGROUND_POLICY.md` for implementation, static results and the new candidate identity. Native disappearance of the bands remains Unknown until an independently approved session loads that candidate.

The user accepts vegetation placement provisionally, reports minor tree flicker as non-priority, and prefers progress toward viable regions and an automated connection workflow. Tree LOD/alpha/shader changes, utility-pole repositioning and a general visual redesign are not implemented. Previously accepted basic driving remains accepted at its original scope; this session adds no numerical physical-equivalence claim.

## Runtime health observations

The engine reported level loading in 32.983 seconds. Whole-process sampling recorded 1,045 samples, maximum working set 4,021,755,904 bytes (about 3.75 GiB), and maximum private bytes 6,394,392,576 bytes (about 5.96 GiB). These include the entire session, not isolated stage residency. Compare them with the previous single-session references as context, not a controlled benchmark.

The single console-open precheck exposes instantaneous/average FPS and adapter-memory snapshots. They are not sustained performance measurements, percentile frame times or per-map VRAM usage, and no such benchmark verdict is claimed. All 262 error records are late D3D12MA shutdown diagnostics, with logged allocation-size sum 4,767,744 bytes; 62 of 76 warnings concern the transient rendering pool. These counts remain separate health observations, not proof of a map-specific leak. No graphics setting, renderer, asset LOD or resource lifetime is changed on that basis.

## Independent verification

`reports/p25r_observation_qa01/review.local.json` records **33/33 evidence-review checks**, including actual current integrity hashes, one authored mission, all 1,328 expected active canonical shape import starts, normal exit, cloud-group error absence and preservation of both protocol failures. This is not a 33/33 visual-protocol pass. `screenshots_review.local.json` independently verifies the four copied image payloads and reviews their visible content.

`reports/p25r_visual_followup01/review.local.json` independently checks the eleven candidate observations and source-qualified TSStatic coverage: 2,362 original TSStatic names plus only the disclosed, noncolliding forest-mesh omitted-position witness. It confirms that the pipeline did not introduce a utility pole. Both independent reviews are read-only with respect to frozen source, build, profile and session evidence.

## Next boundary

No game launch, runtime staging, consumed-profile reuse or additional cleanup is performed by this follow-up. The existing accepted two-region world remains reproducible. The shell-free candidate is a separate local/private generated build, pending native visual confirmation.

There is no need to restart the consumed Observation merely to fill missing camera labels. Future native approval must name the new package/profile and concrete observations. Connector implementation, new landscapes and final region placement remain separate scopes; the user's stated next priority is a reusable connection workflow in the same continuous world, not another independent compatibility demonstration.
