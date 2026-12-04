# P2.0R independent Windows-context review

Observed on 2026-11-06 through read-only commands in the current Codex command context. No BeamNG start, write probe, permission change, registry change, profile change, installation change or Steam-option change was performed. This report is the only file written by this reviewer.

## Observed — present identity and environment

- `whoami /user`: `DESKTOP-J688B68\WypSteur`, SID `S-1-5-21-1768557270-2341564667-3314389917-1001`.
- `whoami /groups`: medium integrity; local administrator membership is deny-only. Current Python token queries: elevation 0, UIAccess 0, IsAppContainer 0, TokenVirtualizationAllowed 1, TokenVirtualizationEnabled 0. No escalation occurred.
- `GetCurrentPackageFullName` and `GetCurrentPackageFamilyName` in the current Python process return 15700 (no package identity). This does **not** establish absence of filesystem path redirection; the independent path-handle observations below show redirection in this context.
- USERPROFILE `C:\Users\WypSteur`; LOCALAPPDATA `C:\Users\WypSteur\AppData\Local`; APPDATA `C:\Users\WypSteur\AppData\Roaming`; TEMP and TMP `C:\Users\WypSteur\AppData\Local\Temp`; SystemRoot `C:\Windows`; AMD64 process architecture. No present environment variable name matches `BEAMNG|STEAM|COMPAT|DXGI|VULKAN`.
- Current command parent chain includes Codex and PowerShell; Steam is running. No BeamNG process was present. This is a current snapshot, **not** a reconstructed token/environment for the three already exited children.
- Available space observed: C 11,751,313,408 bytes; D 69,678,010,368 bytes. Disk exhaustion is not evident at observation time; this is not a historical free-space measurement.

## Verified by test — current path identity and non-mutating access check

The logical root `C:\Users\WypSteur\AppData\Local\BeamNG_P2\akina` and its `current` child exist. The Akagi root does not exist. The normal profile also exists.

In the **current command context**, both `Path.resolve()` and an existing-directory Windows handle's `GetFinalPathNameByHandleW` resolve the logical isolated path to:

```text
C:\Users\WypSteur\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\BeamNG_P2\akina
```

`os.path.samefile(logical_root, package_root)` is true. `os.path.samefile(isolated_current, normal_current)` is false. Even the `\\?\` extended spelling of the logical root opens the package-cache backing path in this context. Directory attributes do not identify a link/reparse-point mapping. These observations establish the resolver/handle view here; they do **not** establish what a Steam-launched or otherwise differently created future game process will resolve.

Read-only `Get-Acl` shows WypSteur FullControl on the isolated parent, Akina root, its current child, TEMP and normal current profile. No deny ACE was observed on inspected isolated paths. The isolated paths inherit ACL entries including CodexSandboxUsers ReadAndExecute and a capability SID FullControl. The normal profile has the usual System/Administrators/WypSteur FullControl entries. Membership or ownership alone is not a complete effective-access test.

A non-mutating Windows handle check requested `FILE_ADD_FILE | FILE_ADD_SUBDIRECTORY` (0x6) with `CreateFileW`, `OPEN_EXISTING` (3), share read/write/delete (7), `FILE_FLAG_BACKUP_SEMANTICS` (0x02000000). Handles opened successfully for:

- logical BeamNG_P2 parent;
- logical Akina root;
- logical Akina/current;
- TEMP;
- extended-spelling logical Akina root.

Every successful handle was closed. This creates **nothing** and writes **nothing**; it proves the current token can obtain those directory access rights. It does not prove that BeamNG successfully creates/writes files, that all descendants allow writes, that there is no later security-policy interception, or that previous/future child tokens and path resolution match.

## Observed — relevant configuration only

- `HKCU\Software\BeamNG\BeamNG.drive` is absent in both Registry32 and Registry64 views; no userpath_override was observed. Absence is not evidence that an override is required or that it causes the failure.
- Present Steam executable/path comes from HKCU Valve Steam and identifies the installed Steam executable under Program Files (x86).
- Targeted parsing of app `284160` entries in two existing Steam `userdata/*/config/localconfig.vdf` files found **no LaunchOptions key in either app entry**. Unrelated app/account configuration was not printed. The relevant entry with play history has a cloud state of synchronized. This is present persistent configuration, not proof of the exact options Steam used in a historical process.
- Existing discovery evidence: global BeamNG INI contains version and installPath, no userFolder; installation startup.ini UserPath is blank. The root reviewer handles fresh protected-file comparison and official documentation.

## Evidence-ranked interpretations

| Interpretation | Assessment |
|---|---|
| An obvious deny ACL prevents the present Codex token opening the isolated directory with child-creation rights | Not supported by inspected ACLs and successful non-mutating handle checks. Historical game-token access remains Unknown. |
| The isolated directory is syntactically invalid, absent, identical to the normal profile, or the volume is currently full | Not supported by the observed existing paths, distinct file identities, successful handles and current free space. |
| Logical userpath resolution differs by launch context | Plausible and important to isolate: actual package-cache backing is observed, but historical child-token/namespace resolution was not captured. Not a proven cause. |
| Working-directory change contributes to the revised early failure | Plausible confound: root reconstructed no explicit WorkingDirectory on attempt 1 versus explicit install root on both retries. Exact prior actual CWD was not recorded. Requires a controlled comparison, not a repair assumption. |
| Steam launch options inject a conflicting userpath | No current app284160 LaunchOptions key found. Historical injected argv remains Unknown without launcher/process evidence. |
| Missing registry override, Defender, Steam requirement or defective executable explains the failure | Unsupported by this review; do not promote any to a conclusion. |

## Proposed — smallest next distinction

Prefer a user-performed ordinary Steam/launcher control, without changing options, settings, permissions or installation. Record whether the normal launcher and game reach a menu, close normally, then preserve fresh launcher/game logs. Historical normal-profile logs can establish that a particular prior session worked, but do not replace a current control.

If that succeeds, the next reviewed launch should preserve the known working launch context as far as possible and introduce only the minimum userpath change, with effective canonical userpath verified before map staging. Do not silently translate to another directory or assume the Codex logical alias has the same meaning outside Codex. Any game launch still requires renewed explicit user authorization.

## Unknown — evidence not retroactively recoverable here

Exact environment blocks, effective child access tokens, mandatory integrity/package attributes and actual current directories of the three exited game processes were not saved. Present context cannot replace those historical measurements. No direct failing filesystem operation, attempted Win32 path, underlying Win32 error, or call stack explaining the third attempt's user-directory exit is available from these commands.
