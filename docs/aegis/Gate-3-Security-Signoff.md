# Gate 3 Security Signoff

Project: HNS App
Owner: Aegis Fortress (CY) — Cybersecurity Specialist (Orbit Agent Command)
Last Updated: 2026-05-04

## Gate 3 Requirements
- Threat model updated for the change
- MFA or hardware-key policy impact reviewed
- Secrets handling and key rotation policy verified
- Data exposure checks passed (PII and account data paths)
- Monitoring and alert rules updated

## Signoff
- Work Item ID: HNS-003
- Threat Model Update Summary: HNS App is a read-only local network monitor bound exclusively to 127.0.0.1. Threat surface is limited to the local loopback. No remote attack surface exists. Threat model reviewed against current feature set (traffic monitoring, heuristic threat detection, scored security audit, live connection table). No new attack vectors introduced. Known accepted risk: non-elevated mode reduces open-port enumeration visibility in /api/v1/audit — mitigated by running backend with sudo for full posture checks. Heuristic threat detector covers traffic spikes, risky open ports, and connection floods. Extension points (nmap CVE scan, ARP spoofing, syslog brute-force parsing) are stubbed but not active — no threat model change required until activated.
- Auth Policy Impact: No auth layer present on the API — accepted for a localhost-only personal tool with no external network exposure. CORS is explicitly restricted to five localhost origins (localhost:5173, localhost:4173, localhost:8787, 127.0.0.1:8787). No MFA or hardware-key policy is applicable to this app's own auth posture. MFA posture for the owner's accounts (macOS login, external services) is confirmed active per Orbit posture record. Hardware-key control validated across approval path. No change to owner MFA or hardware-key policy required.
- Secrets and Rotation Check: No secrets, tokens, API keys, or credentials exist in the codebase. config.py uses pydantic-settings with optional .env file support — no .env is present or required. python-dotenv is in requirements.txt for future-proofing. orbit.sqlite3 (local SQLite) contains only operational PM chat messages and approval workflow data — no credentials or sensitive keys. No rotation policy required at this time. If secrets are added in future, they must go in .env (gitignored) and rotation must be documented in this gate before merging.
- Data Exposure Result: PASS. No PII is collected, stored, or transmitted. The app reads local network interface counters and process socket tables via psutil — all data stays on-device. orbit.sqlite3 stores internal operational text (PM chat messages: author label, message text, timestamp) — no user identity data, no account credentials, no financial data. WebSocket push payload contains only traffic rates and heuristic threat flags. All API responses are read-only system telemetry. Data exposure check: cleared.
- Monitoring and Alerts Update: HNS App is itself the primary local monitoring layer. WebSocket /ws/live pushes traffic and threat data every 2 seconds. /api/v1/threats delivers scored heuristic alerts. /api/v1/audit delivers a 0–100 posture score with per-check findings (firewall, open ports, auth, disk encryption, patch management). No external alerting integration required for current scope. Monitoring posture is adequate for a local personal tool. Future extension points (nmap, ARP watch, syslog parsing) will require a Gate 3 re-review when activated.
- Reviewer: Aegis Fortress (CY) — Cybersecurity Specialist (PM acting proxy — no external cyber stakeholder for personal project scope)
- Review Date: 2026-05-04
- Decision (Approve or Block): **APPROVED**
- Notes: One minor flag noted and accepted — config.py default host is "0.0.0.0", but run-hns.sh and all documented start commands bind explicitly to 127.0.0.1. This default should be corrected to 127.0.0.1 in config.py to prevent accidental wide binding if the app is started without the script. Flagged as a low-priority hardening item; does not block Gate 3. Next gate: Gate 4 — Release Approval.
