# Project Orbit Security Governance

This HNS application is under the supervision of the CyberSecurity Specialist (Project Orbit).

## Governance Rule

- For all security-relevant tasks, use the CyberSecurity Specialist agent at `.github/agents/cybersecurity-specialist.agent.md`.
- Security-relevant tasks include: authentication, authorization, network exposure, telemetry/sources, threats, audit logic, privilege elevation, secrets, and API data exposure.

## Working Rules

- Apply least privilege by default.
- Prefer non-root operation; if elevation is required, explicitly document why.
- Use only open-source or cost-free security tooling.
- Provide a short risk/mitigation note for security-impacting changes.
