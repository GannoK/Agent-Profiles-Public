# PSI Agent Profiles Repository Rules (`AGENTS.md`)

## Scope & Authority
- This repository stores declarative, secret-free GTS Personal Systems Intelligence (`psi-*`) agent profile distributions under `hermes/profiles/` and matching `HermesProfileConfig` workspace confinement manifests under `hikari/profiles/`.
- Only `psi-*` engineering and operations profiles belong in this repository; non-PSI profiles, worldbooks, runtime databases (`state.db`, `sessions/`, `logs/`, `memories/`), and secret files remain excluded.
- Do not commit workstation home paths, storage mount paths, Discord snowflakes, or RFC1918 LAN IPv4 addresses.
- Run Python verification scripts with `python3 -B` and `shell=False`, and hold remote mutations behind explicit operator `SEC-BOUND-0007` approval.
