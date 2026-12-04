# P3.5R — Final geometry QA02 and exact contract binding

**Verified by independent static calculation:** `D:\NotSoJapanToge_Geodata\p35r\integrated_geometry_qa02\result.json` passes for the unchanged integrated01 package and native diagnostic contract. No game was staged or launched by this QA.

Package SHA-256: `73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d`.

Diagnostic contract SHA-256: `6defe13efcdd07bbc6451a94530b13fd770c62b10c4ca618b086ac8caf0f1b69`.

The verifier now **rejects** a diagnostic contract whose embedded package SHA or embedded release-manifest SHA does not match the actual inspected files. It also requires the release manifest to bind the actual package. Previously QA01 recorded the actual used file hashes and used the correct pair, but did not enforce this guard against a future caller supplying another contract. QA01 remains valid for its recorded inputs and is retained unchanged; its exact previous verifier is preserved as `integrated_geometry_qa01\verifier_at_review01.py`, with a separate preservation note.

The complete QA02 inspection was rerun, rather than merely relabeling QA01:

| Check | Result |
| --- | --- |
| Source/native-column Forest comparisons | All 69,337; maximum position and basis error 0.0 |
| Scale, ctxid, custom metadata, type/mesh/physical/wind relationships | Preserved; no missing/extra placement files |
| Retained source TSStatic effective native transforms | All 2,354; authored scales and collision omissions preserved |
| Actual packaged original-road seam geometry | Both consumers; source/canonical vertex residual 0.0 m |
| P3.3 cross-section points on actual exterior road edges | Six points at each end; all residuals 0.0 m |
| Actual finite planar DAE geometry under actual native scene bases | Both surfaces; four corners each, upward normals, zero residual |
| Corrected short-ray controls | All 12 isolated using 701 source-collider and 69,337 measured-column Forest bounds plus actual generated geometry |

The native Forest witness establishes the column convention and separate item scale within its tested scope. Existing full corridor clearance covered both hypotheses, so the now-measured convention is a tested subset. The corrected whole-world rendering, collision contact, friction, full Forest native enumeration and continuous traversal are **Unknown** until a newly approved integrated test.

The full method, geometric limits and original QA01 findings remain in `P3_5R_INTEGRATED_GEOMETRY_QA_ADDENDUM.md`. The exact final report set, test log and current code/document fingerprints are in `integrated_geometry_qa02\verification_manifest.json`.

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p35ri_geometry_qa.py --package 'D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip' --contract 'D:\NotSoJapanToge_Geodata\p35r\integrated01\diagnostic_contract.json' --output 'D:\NotSoJapanToge_Geodata\p35r\integrated_geometry_qa_REBUILD'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35ri_geometry_qa.py -v
```

Six tests pass, including negative stale-package and stale-manifest cases. Prior frozen native profiles, sessions, original sources, P3.1S and the failed P3.5 package remain unchanged.
