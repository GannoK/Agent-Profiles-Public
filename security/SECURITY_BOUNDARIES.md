# Security Boundaries — `agent-profiles-public`

## 1. Governance Scope
- **Project ID:** `agent-profiles-public`
- **Schema:** `gts.security.boundaries/v1.1` (`ADR-SEC-0000` / `ADR-IP-0001`)
- **Active Containment Profiles:** `A_CORE_CONTAINMENT`, `B_EPHEMERAL_PROVENANCE`
- **License Tier:** `TIER_1B_SOURCE_AVAILABLE` (`FSL-1.1-ALv2`)

## 2. Declarative Airlock Invariants
- Repository contents are strictly restricted to declarative `psi-*` profile templates, closed Draft 2020-12 JSON schemas, and offline `shell=False` validation tools.
- Runtime databases, session logs, non-PSI profiles, and credential files are blocked by `.gitignore` and verified absent via `tools/scan_redaction.py`.

## 3. Promotion & Export Controls
- Public Tier 1B sanitization runs one-way through `tools/export_public.py` into a disjoint Git repository (`Agent-Profiles-Public`).
- Remote pushes remain gated behind explicit operator `SEC-BOUND-0007` review.

## 4. Blast Radius Matrix
| Component | Containment Domain | Failure / Compromise Impact | Enforced Control |
| :--- | :--- | :--- | :--- |
| `hermes/profiles/psi-*` | Declarative PSI Hermes distributions | Malformed YAML or missing template breaks profile install | Verified offline in isolated `HERMES_HOME` via `hermes profile install` and `hermes doctor` |
| `hikari/profiles/psi-*.json` | `HermesProfileConfig` safe-root registry | Cross-workspace traversal if `default_cwd` escapes `safe_roots` | Validated by `HermesProfileRegistry.from_bot_entries` and `isolate()` |
| `schemas/*.schema.json` | Closed Draft 2020-12 schema contracts | Schema drift admits non-PSI records or unvalidated keys | Enforced with `additionalProperties: false` and `^psi-` pattern matching |
| `tools/scan_redaction.py` & `tools/export_public.py` | Pre-commit & public release airlock | Accidental leak of local paths, LAN IPs, snowflakes, or internal slugs | Counts-only zero-hit exit-code gate across `git ls-files` |
