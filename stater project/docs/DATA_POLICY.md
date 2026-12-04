# Data, rights, and provenance

Keep `data/source_maps/` local and ignored by Git. This applies even when the port author says reuse is allowed until all relevant rights are clarified. Original Initial D / SEGA content may have a distinct rights holder. Public redistribution, modification, and private use can have different constraints.

Add one row per source or asset family in `data/rights.csv`. Record:
- Source URL and exact archive/version/hash
- Asset category and origin
- Rights holder(s) when known
- Permission evidence reference
- Allowed private/local use, modification and redistribution (separate fields)
- Required credits, attribution and license conditions
- Status: unknown / local-only / explicitly cleared / forbidden

OSM and elevation datasets have their own licenses. Check attribution, data sharing and derivative requirements before embedding source datasets or generated data in a released mod. Do not assume open access implies unconditional redistribution.

Do not transmit proprietary raw archives to remote cloud tooling without reviewing applicable terms and permissions. Prefer local archive inventory and selectively report metadata to Codex.
