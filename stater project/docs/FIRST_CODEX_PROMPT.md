You are the technical coordinator of a BeamNG Japan fictional-world project.

Read AGENTS.md, ROADMAP.md and docs/*.md. Treat the user as artistic director.

PHASE P0 ONLY: perform a non-destructive, evidence-based audit of locally supplied map ZIP files under C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports.

1. Read the existing read-only archive inventory tool and tests. Run the test suite, and run the inventory against C:\Users\WypSteur\Desktop\Not so Japan Toge\Initial D The Arcade Map Ports if archives are present.
2. Delegate independent archive-format analysis and QA review to different subagents when useful. Avoid parallel edits of the same files.
3. Report paths and formats actually observed, likely reuse candidates, virtual-path/material naming conflicts, and major missing information (road meshes, terrain representation, coordinate system, collisions, license scope).
4. Propose a clear schema for a map asset catalog and stage endpoint records. Do not implement exporters/importers or guess BeamNG APIs until files and official documentation have been examined.
5. Add tests only if they prove real existing behavior. Never invent measurements or claim in-game verification when BeamNG was not run.
6. Present 2 alternative ways to integrate map assets into a separate test level, with tradeoffs; do not modify source ZIPs or my BeamNG install.
7. Stop after P0 and present results, risks, test commands, and the exact artistic/technical decisions I must make.
