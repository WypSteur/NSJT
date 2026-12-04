# BeamNG Japan World — Codex starter

A project workspace for building a **fictional but coherent Japanese driving world** by connecting pre-existing, independently licensed touge stages with procedural highways, valleys, towns, and vegetation.

This starter is **not a finished BeamNG map**. It provides a controlled Codex setup, scoped subagents, project/quality instructions, and a real read-only ZIP archive inventory tool.

## Prerequisites

- Windows 11, current Codex CLI, Git, Python 3.12+ (Python 3.11 works for the inventory script), Blender, and BeamNG.drive installed separately.
- Install Codex: `npm install -g @openai/codex`
- `codex --version`, `python --version`, `git --version` should work in PowerShell.
- Run Codex **from this repository**, not from the BeamNG installation directory.
- Log in interactively to Codex using your available ChatGPT account or supported authentication method.
- Project-scoped `.codex/config.toml` requires the project to be marked trusted in Codex. Run `/status` to inspect effective settings.
- Change `model = "gpt-6.1-sol"` to a model shown by `/model` if it is not available for your account.

## First run (PowerShell)

```powershell
cd C:\path\to\beamng-japan-codex-starter
# Create an initial checkpoint after you inspect the files
 git init
 git add .
 git commit -m "Initialize BeamNG world generation harness"
# Put source maps in data/source_maps locally. They are ignored by Git.
python tools/audit_map_archives.py data/source_maps --output reports/map_inventory.json
python -m unittest discover -s tests -v
codex
```

Then paste `docs/FIRST_CODEX_PROMPT.md` to Codex. Inspect `/model`, `/permissions`, `/status`, and `/subagents`. Do not enable full filesystem access by default.

## Configuration philosophy

- The root agent uses GPT-6.1 Sol at high reasoning; small inventory tasks can use Luna.
- Max three simultaneous subagents at the start; parallelize independent read-only analysis, not overlapping edits.
- Default access is `workspace-write` with `on-request` approvals. Do not authorize modifications in the source map archives, original installs, or broad downloads.
- Keep proprietary/copyrighted map ZIP files outside Git; store only metadata/reports and explicitly licensed or self-created artifacts in the repository.
- Windows sandbox setting prefers MXC on compatible machines; review fallback behavior with `/status`.
- Exact rendering integration, file structures, game API commands, and terrain design must be verified on actual imported maps before being hard-coded.

## Layout

```
.codex/config.toml          # local Codex defaults
.codex/agents/              # scoped agents
AGENTS.md                   # durable instructions
ROADMAP.md                  # staged goals and gates
docs/ART_DIRECTION.md       # user-controlled aesthetic constraints
docs/QUALITY_GATES.md       # objective validation contract
docs/DATA_POLICY.md         # provenance and rights
docs/FIRST_CODEX_PROMPT.md  # paste into Codex
schemas/stage.sample.json   # data contract example
data/source_maps/           # local source ZIPs; ignored by Git
data/rights.csv             # provenance ledger template
tools/audit_map_archives.py # read-only ZIP inventory
tests/                     # automated checks
reports/                    # generated inventory; ignored by Git
```

## Scope of the included archive auditor

The script reads ZIP **directory metadata only** (paths, sizes, ZIP CRCs, categories) without extraction, copying, modifying or interpreting original assets. It flags duplicate paths and possible virtual-path conflicts as leads for follow-up, not confirmed in-game incompatibilities. It **cannot** validate geometry, road endpoints, actual collisions or BeamNG loadability; these need later parsers and in-game testing.

## Test command

```powershell
python -m unittest discover -s tests -v
```

## Documentation

- Codex configuration: https://learn.chatgpt.com/docs/config-file/config-basic
- Custom subagents: https://learn.chatgpt.com/docs/agent-configuration/subagents
- Codex models: https://learn.chatgpt.com/docs/models
- BeamNG World Editor: https://documentation.beamng.com/world_editor/overview/
- BeamNG Biome Tool: https://documentation.beamng.com/world_editor/tools/biome_tool/
