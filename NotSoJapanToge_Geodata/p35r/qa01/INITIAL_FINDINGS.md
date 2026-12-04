# Independent P3.5R review

The scene-only recovery component passes independent offline comparison. This review script does not import compiler transform math. It reads both original ZIPs, the accepted package, failed release01, actual scene01 overlay and frozen native observations.

- 2,395 transformed source records checked, including 2,354 retained TSStatic objects.
- All canonical nontransform fields and authored scale/omissions preserved. Thirteen PointLight/DecalRoad orientation omissions remain omitted.
- 2,382 source-object native matrices corroborate consecutive serialized column triplets (maximum error 2.98e-8). The two additional finite plane native consumers bring the retained native matrix count to 2,384.
- The old convention is rejected for 2,378 source matrices and both plane consumers. New source-object maximum matrix error is 1.11e-16.
- Existing DAE planar vertices plus independently decoded scene transforms reproduce all four intended corners within 2.04e-12 m. Old corner displacements reach 37.9883 m (Akina) and 127.5478 m (Akagi).
- Geometry, materials, textures and Forest placement payloads are not re-emitted by scene01. This is not a complete integrated runtime package.
- Eleven native-transform tests passed. Nine forest witness tests passed before collector-hardening follow-up.

The six original asymmetric Forest witnesses and competing candidate encodings provide a discriminating experiment. Installed forestEditor.lua supplies read-only getItems/getTransform/getColumn4F/getPosition/getScale/getData/getID/getShapeFile usage. This does not establish native Forest JSON ordering; that remains Unknown.

Before approving exact runtime tooling, collector hardening was requested for STOP markers, unexpected observation identities, nonfinite scale and completion mission mismatch. Runtime wrapper and its tests are under construction and have not yet received final QA.

Integrated unrestricted driving remains Blocked. No profile/staging/game actions were performed by this reviewer.
