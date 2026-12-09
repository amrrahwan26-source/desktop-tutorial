"""Optional READ-ONLY real-network connector (skeleton).
Implemented: ICMP reachability against an explicit allow-list of IPs/CIDRs owned by the user.
Not implemented yet: SNMP interface status, SSH config reads (extend here)."""
import ipaddress, os, platform, subprocess


def _allowed():
    nets = []
    for part in os.getenv("REAL_ALLOWED_NETWORKS", "").split(","):
        if part.strip(): nets.append(ipaddress.ip_network(part.strip(), strict=False))
    return nets


def status():
    allowed = _allowed()
    return {"state": "configured" if allowed else "not_configured", "connected": False,
            "read_only": True, "capabilities": ["icmp_ping"], "allowed_networks": [str(n) for n in allowed]}


def ping(ip):
    """Ping one host; refuses anything outside REAL_ALLOWED_NETWORKS. No user-supplied shell input."""
    addr = ipaddress.IPv4Address(ip)
    if not any(addr in n for n in _allowed()): raise PermissionError("target not in REAL_ALLOWED_NETWORKS")
    flag = "-n" if platform.system() == "Windows" else "-c"
    p = subprocess.run(["ping", flag, "2", "-W" if flag == "-c" else "-w", "2", str(addr)], capture_output=True, text=True, timeout=10)
    return {"ip": str(addr), "reachable": p.returncode == 0, "source": "measured"}
