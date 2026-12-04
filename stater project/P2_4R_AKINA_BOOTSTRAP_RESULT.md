# P2.4R complete-Akina bootstrap — native success, wrapper post-exit failure

2026-11-13. **Game initialization/shutdown observed; wrapper completion Failed. Candidate remains locked.** No map has loaded, no canonical package/logger has been staged, and no second start/retry has occurred.

The user performed the one authorized empty-menu Bootstrap and reported the game closed. The frozen wrapper closure records `Launched=true`, `Staged=false`, `ExitCode=0`, no collection errors, but a non-null `Failure`. Preserve that failure; do not call the entire wrapper successful or invent the missing `exit.local.json`.

## Actual native evidence

- Correct effective `C:\Users\WypSteur\BeamNG_P24R\akina01\current` command-line userpath,0.40.5/build302427, D3D12 initialization.
- Steam inactive, Steam Cloud inactive and command listener disabled; no level-loading/loaded event.
- Engine log ends with normal shutdown;0 error-severity records,2 warnings (swapchain client extent and UI router signature). Log59,435bytes, SHA-256 `b96fa514b6c880c8d847cda3abf334feb330e67bdfb6896e1a4e248986822c09`.
- Empty mods database, no ZIPs or loose level/Lua overrides. No BeamNG process remains running.
- Independent27/27 review verifies13sources,27engine records,55toolchain files,9,905retained files and66protected files through preparation/before/after/current. Historical normal-profile drift is not erased or reattributed.

Evidence: `reports/p24r_candidate_runtime01/session_bootstrap01/`, `reports/p24r_candidate_bootstrap_qa/review.local.json`, reproducer `verify_bootstrap.local.py`. Frozen closure SHA-256 `99a09918f2712492864864fedc87583f892eead97a4d5e182b43b8456967420a`.

## Reproduced project-script defect

After `WaitForExit`, the wrapper stored the native exit code0 in `$exitCode`. It then attempted its optional memory summary **before** writing `exit.local.json`. Memory samples were OrderedDictionary objects; native Windows PowerShell5.1 `Measure-Object -Property WorkingSetBytes -Maximum` fails for that representation under the wrapper's terminating-error policy. The same exact French error was reproduced with fixture data only:

> Impossible de traiter l’argument car la valeur de l’argument « Property » n’est pas valide.

The original full error is retained verbatim in closure and review JSON. `[pscustomobject]` samples expose the intended properties and the fixture correctly computes maximum working/private values789/900. These are test fixture numbers, **not BeamNG measurements**. No actual session memory values are reconstructed; memory evidence is Unknown.

Reproduce without a game/process/profile:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File reports/p24r_candidate_bootstrap_review/reproduce_memory.ps1
```

The observed shell is5.1.22621.4391. The regression reproduction and native closure errors match exactly; no game startup cause or source-map defect is inferred from this post-exit exception.

## Controlled continuation policy

The old clean-closure gate **still rejects this session** because Failure is non-null. Old tools, failed records, original proposal and consumed Bootstrap remain unchanged. The unused original Candidate gate is suspended (authorizationfalse/budget0); the prior plan is retained before suspension. No fake exit record or cleared Failure is permitted.

Prepare a versioned Candidate-only continuation that requires the exact reviewed closure/log/reproduction, current unchanged empty bootstrap profile, all original source/engine/toolchain/retention/protected pins, and a fresh evidence session. Preserve the bootstrap profile data in project reports before any future staging. The revised wrapper writes the native exit record before optional memory summarization, uses proper PSCustomObject samples, and retains optional metric errors separately without replacing native evidence.

This is a proposed continuation of the already planned complete-Akina test, **not another Bootstrap or blind retry**. Package, logger, executable, CWD, renderer and flags remain unchanged. The user's approved stop-on-failure boundary requires an explicit amended-scope approval before staging or launching through the revised wrapper. Native complete-stage compatibility, terrain/forest behavior and vehicle contact remain Unknown.

Root review: `reports/p24r_candidate_bootstrap_review/verification.local.json`. Revised scope: `P2_4R_AKINA_RUNTIME_CONTINUATION.md` once prepared.
