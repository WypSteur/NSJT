# P2.1C independent QA — preparation

Status: Verified by static checks only; runtime isolation Unknown. No staging or launch.

The existing release02 skin fixture passes its actual source-backed verifier. An independent comparison confirms seven checks: each generated source material equals its archive definition after restoring only name/mapTo; Akina preserves opacityMap, Akagi omits it; source archive hashes match both pins; original fixture invariants remain valid. See static_preparation.local.json. The other two variants were only read for verification and were not launched.

The four generated TSStatic instances preserve original DAE references, rotations, collision/decal None, ambient and instance-render data. Original-flag instances retain authored isRenderEnabled:false; two explicitly labelled visibility diagnostics set it true. Native rendering-query semantics remained ambiguous in P2.1B and should not be treated as an appearance oracle.

## Official-document check

Observed current official TSStatic documentation on 2026-11-07: https://documentation.beamng.com/modding/levels/level_classes/tsstatic/#skin documents prefix substitutions, including explicit old=new pairs. This supports the exact full-slot prefix replacement in the candidate. It does not establish that installed 0.40.5 effective per-instance rendering has been isolated.

Official materials format documentation https://documentation.beamng.com/modding/file_formats/materials/ describes mesh-target matching via mapTo and unique loaded material identities. Name registration and mapTo declarations alone do not prove which renderer instance uses an object.

## Acceptance restriction

The unchanged prepared mainLevel.lua inspects returned material-name strings, global objects, raw target names and authored skin. These are useful provenance observations but cannot by themselves prove effective draw binding. A preparation that calls this a passed isolation test without stronger supported inspector evidence must be rejected. Missing effective-binding evidence is Unknown, even when both global definitions retain the intended fields and screenshots look similar. Common color/normal/roughness DDS payloads match across sources, so ordinary appearance is a weak discriminator; the Akina opacity field is not proven visually active.

Runtime-wrapper and final documentation review pending their creation. No source content, completed profile, previously pinned toolchain or build was edited by QA.
