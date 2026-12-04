# P3.4 typed native-before CLI amendment

2026-11-25. **Passed static review; no native or staging/start authorization.** The final narrow wrapper amendment replaces embedded PowerShell Python `-c` strings with `p34_runtime.py native-before PLAN PHASE`. The new function checks exact plan/phase, immutable scope, fresh discovery and before-snapshot protected integrity in the same order before profile/staging writes. It performs no launch or staging.

Three independent in-memory negative guard checks reject changed immutable scope, invalid fresh engine discovery and protected-state mismatch (`native_before03_checks.local.json`). Seven P3.4 tests pass independently, zero skips,1.743s (`tests_host03.txt`), and native PowerShell parser validation passes. `final_review03.local.json` preserves the earlier reviews and carries updated exact code hashes. Evidence root02/profile target/fixture03/logger remain unchanged. Concrete post-preparation review remains pending, separate from pinned QA.
