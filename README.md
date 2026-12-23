IN ACTIVE PROGRESS OF BUILDING OUT THE PSI OPEN SPEC!!!!

Updates will come as I find the appropriate time and patch versions as they come along, no current roadmap or release time frame, and the built in tutorials on how to use these DevOps/SecOps agents are a must before I release, so please be patient. Thanks! Have a great day!

# Agent-Profiles-Public (Sanitized PSI Profile Distributions)

Declarative, secret-free Personal Systems Intelligence (`psi-*`) Hermes profile distributions (`hermes/profiles/psi-*`) and matching Hikari `HermesProfileConfig` workspace confinement manifests (`hikari/profiles/psi-*.json`).

## Quick Install (Hermes)
```bash
hermes profile install ./hermes/profiles/psi-ops
hermes profile install ./hermes/profiles/psi-arch
```

Copy `.env.EXAMPLE` (or `.env.example`) to `.env` inside your installed profile and populate your local environment settings before launching.
