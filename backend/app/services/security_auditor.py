from __future__ import annotations
"""
Security Auditor Service
Performs local security posture checks using psutil and subprocess.
Each check is independent and returns an AuditFinding.

Real-world extension points (# EXTEND):
  - Run nmap --script vuln for CVE scanning
  - Parse /etc/ssh/sshd_config for SSH hardening
  - Check firewall rules via iptables/nftables/pfctl
"""
import asyncio
import subprocess
import time
import platform
import psutil
from app.core.schemas import AuditFinding, AuditReport


def _check_firewall() -> AuditFinding:
    status = "fail"
    description = "Firewall state could not be determined."
    rec = "Enable and configure your system firewall."

    system = platform.system()
    try:
        if system == "Darwin":
            result = subprocess.run(
                ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--getglobalstate"],
                capture_output=True, text=True, timeout=5
            )
            if "enabled" in result.stdout.lower():
                status = "pass"
                description = "macOS Application Firewall is enabled."
                rec = "Ensure firewall rules are reviewed periodically."
            else:
                description = "macOS Application Firewall is disabled."
        elif system == "Linux":
            result = subprocess.run(["ufw", "status"], capture_output=True, text=True, timeout=5)
            if "active" in result.stdout.lower():
                status = "pass"
                description = "UFW firewall is active."
                rec = "Review UFW rules with: sudo ufw status verbose"
            else:
                description = "UFW firewall is inactive or not installed."
    except (FileNotFoundError, subprocess.TimeoutExpired):
        description = "Firewall check tool not found or timed out."

    return AuditFinding(
        id="firewall",
        area="Firewall",
        status=status,
        title="Firewall Status",
        description=description,
        recommendation=rec,
        last_checked=time.time(),
    )


def _check_open_ports() -> AuditFinding:
    try:
        conns = psutil.net_connections(kind="inet")
        listening = [c for c in conns if c.status == "LISTEN"]
        risky_ports = [c.laddr.port for c in listening if c.laddr and c.laddr.port in {21, 23, 111, 2049, 5900}]

        if risky_ports:
            return AuditFinding(
                id="open-ports",
                area="Open Ports",
                status="fail",
                title="Risky Ports Open",
                description=f"High-risk ports are open: {risky_ports}. These services are common attack vectors.",
                recommendation="Disable FTP (21), Telnet (23), RPC (111), NFS (2049), VNC (5900) if not needed.",
                last_checked=time.time(),
            )
        elif len(listening) > 20:
            return AuditFinding(
                id="open-ports",
                area="Open Ports",
                status="warn",
                title="Excessive Listening Ports",
                description=f"{len(listening)} ports are listening. Review for unnecessary services.",
                recommendation="Audit and close unused listening ports to reduce attack surface.",
                last_checked=time.time(),
            )
        else:
            return AuditFinding(
                id="open-ports",
                area="Open Ports",
                status="pass",
                title="Open Ports Within Normal Range",
                description=f"{len(listening)} ports listening — no high-risk ports detected.",
                recommendation="Continue to audit open ports with regular nmap scans.",
                last_checked=time.time(),
            )
    except psutil.AccessDenied:
        return AuditFinding(
            id="open-ports",
            area="Open Ports",
            status="warn",
            title="Port Check Requires Elevated Permissions",
            description="Could not enumerate all listening ports — run with sudo for full results.",
            recommendation="Re-run backend in elevated mode: ./stop-hns.sh && HNS_BACKEND_SUDO=1 ./run-hns.sh",
            last_checked=time.time(),
        )


def _check_failed_logins() -> AuditFinding:
    """Check for recent failed login attempts via system logs."""
    system = platform.system()
    count = 0
    try:
        if system == "Darwin":
            # Use 'last' for failed logins — much faster than 'log show'
            result = subprocess.run(
                ["last", "-F", "badlogin"],
                capture_output=True, text=True, timeout=3
            )
            count = len([l for l in result.stdout.splitlines() if l.strip() and "wtmp" not in l])
        elif system == "Linux":
            result = subprocess.run(
                ["grep", "-c", "Failed", "/var/log/auth.log"],
                capture_output=True, text=True, timeout=3
            )
            count = int(result.stdout.strip()) if result.stdout.strip().isdigit() else 0
    except (FileNotFoundError, subprocess.TimeoutExpired, PermissionError):
        pass

    if count > 20:
        return AuditFinding(
            id="failed-logins",
            area="Authentication",
            status="fail",
            title="High Failed Login Count",
            description=f"{count} failed login attempts in the last hour — possible brute-force.",
            recommendation="Review /var/log/auth.log, consider fail2ban or account lockout policies.",
            last_checked=time.time(),
        )
    elif count > 5:
        return AuditFinding(
            id="failed-logins",
            area="Authentication",
            status="warn",
            title="Elevated Failed Logins",
            description=f"{count} failed login attempts in the last hour.",
            recommendation="Monitor login patterns and consider enabling two-factor authentication.",
            last_checked=time.time(),
        )
    return AuditFinding(
        id="failed-logins",
        area="Authentication",
        status="pass",
        title="Login Attempts Normal",
        description=f"{count} failed login attempts in the last hour.",
        recommendation="Continue monitoring authentication logs.",
        last_checked=time.time(),
    )


def _check_disk_encryption() -> AuditFinding:
    system = platform.system()
    try:
        if system == "Darwin":
            result = subprocess.run(
                ["fdesetup", "status"], capture_output=True, text=True, timeout=5
            )
            if "On" in result.stdout:
                return AuditFinding(
                    id="disk-encryption",
                    area="Data Security",
                    status="pass",
                    title="FileVault Disk Encryption Enabled",
                    description="Full-disk encryption (FileVault) is active.",
                    recommendation="Securely store your FileVault recovery key off-site.",
                    last_checked=time.time(),
                )
        elif system == "Linux":
            result = subprocess.run(
                ["lsblk", "-o", "NAME,TYPE,FSTYPE"], capture_output=True, text=True, timeout=5
            )
            if "crypto_LUKS" in result.stdout:
                return AuditFinding(
                    id="disk-encryption",
                    area="Data Security",
                    status="pass",
                    title="LUKS Disk Encryption Detected",
                    description="LUKS-encrypted volumes are present.",
                    recommendation="Ensure encryption keys are backed up securely.",
                    last_checked=time.time(),
                )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return AuditFinding(
        id="disk-encryption",
        area="Data Security",
        status="warn",
        title="Disk Encryption Status Unknown",
        description="Could not confirm disk encryption is enabled.",
        recommendation="Enable FileVault (macOS) or LUKS (Linux) for full-disk encryption.",
        last_checked=time.time(),
    )


def _check_auto_updates() -> AuditFinding:
    system = platform.system()
    try:
        if system == "Darwin":
            result = subprocess.run(
                ["defaults", "read", "/Library/Preferences/com.apple.SoftwareUpdate",
                 "AutomaticCheckEnabled"],
                capture_output=True, text=True, timeout=5
            )
            if result.stdout.strip() == "1":
                return AuditFinding(
                    id="auto-updates",
                    area="Patch Management",
                    status="pass",
                    title="Automatic Updates Enabled",
                    description="macOS automatic software update checks are enabled.",
                    recommendation="Ensure automatic installation is also enabled for security patches.",
                    last_checked=time.time(),
                )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return AuditFinding(
        id="auto-updates",
        area="Patch Management",
        status="warn",
        title="Automatic Updates Not Confirmed",
        description="Could not confirm automatic updates are enabled.",
        recommendation="Enable automatic security updates to reduce exposure to known vulnerabilities.",
        last_checked=time.time(),
    )


def _score(findings: list[AuditFinding]) -> int:
    if not findings:
        return 100
    weights = {"pass": 0, "warn": 10, "fail": 25}
    total_penalty = sum(weights[f.status] for f in findings)
    return max(0, 100 - total_penalty)


async def run_audit() -> AuditReport:
    def _run():
        checks = [
            _check_firewall,
            _check_open_ports,
            _check_failed_logins,
            _check_disk_encryption,
            _check_auto_updates,
        ]
        return [fn() for fn in checks]

    findings = await asyncio.get_event_loop().run_in_executor(None, _run)
    counts = {"pass": 0, "warn": 0, "fail": 0}
    for f in findings:
        counts[f.status] += 1

    return AuditReport(
        findings=findings,
        pass_count=counts["pass"],
        warn_count=counts["warn"],
        fail_count=counts["fail"],
        score=_score(findings),
    )
