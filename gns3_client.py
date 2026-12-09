"""Per-user, READ-ONLY GNS3 v2 REST client. Credentials are passed in per call and never stored or logged."""
import ipaddress, json, os, re, socket
from urllib.parse import urlparse
import requests

MAX_BODY = 5 * 1024 * 1024
_UUID = re.compile(r"^[0-9a-fA-F-]{36}$")


class Gns3Error(Exception):
    pass


def validate_url(url):
    """Accept only scheme://host[:port]; refuse credentials, paths and link-local addresses (SSRF hardening)."""
    u = urlparse(str(url or "").strip())
    try:
        port = u.port
    except ValueError:
        raise Gns3Error("invalid port in URL")
    if u.scheme not in ("http", "https") or not u.hostname:
        raise Gns3Error("URL must look like http://host:3080")
    if u.username or u.password:
        raise Gns3Error("do not put credentials in the URL")
    if u.path not in ("", "/") or u.query or u.fragment:
        raise Gns3Error("URL must contain only scheme, host and port")
    host = u.hostname.lower()
    allowed = [h.strip().lower() for h in os.getenv("GNS3_ALLOWED_HOSTS", "").split(",") if h.strip()]
    if allowed and host not in allowed:
        raise Gns3Error("this host is not in the server's GNS3_ALLOWED_HOSTS list")
    port = port or (443 if u.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise Gns3Error("host name could not be resolved")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
            raise Gns3Error("this address is not allowed")
    return f"{u.scheme}://{'[' + host + ']' if ':' in host else host}:{port}"


class Gns3Client:
    def __init__(self, url, username=None, password=None):
        self.base = validate_url(url)
        self.auth = (username, password or "") if username else None

    def _get(self, path):
        try:
            r = requests.get(f"{self.base}/v2{path}", auth=self.auth, timeout=(3, 10), allow_redirects=False, stream=True)
        except requests.RequestException:
            raise Gns3Error("could not reach the GNS3 server (check URL, firewall and that GNS3 is running)")
        try:
            if r.status_code == 401: raise Gns3Error("authentication failed (check username/password)")
            if 300 <= r.status_code < 400: raise Gns3Error("server redirected the request; use the final URL")
            if r.status_code == 404: raise Gns3Error("not found (wrong project id, or not a GNS3 2.x server)")
            if r.status_code >= 400: raise Gns3Error(f"GNS3 server returned HTTP {r.status_code}")
            body, size = [], 0
            for chunk in r.iter_content(65536):
                size += len(chunk)
                if size > MAX_BODY: raise Gns3Error("response too large")
                body.append(chunk)
        finally:
            r.close()
        try:
            return json.loads(b"".join(body))
        except ValueError:
            raise Gns3Error("server did not return JSON (is this a GNS3 server?)")

    def version(self):
        v = self._get("/version")
        ver = str(v.get("version", "")) if isinstance(v, dict) else ""
        return {"version": ver, "warning": "GNS3 3.x is not verified with this connector" if ver.startswith("3.") else None}

    def projects(self):
        return [{"id": p.get("project_id"), "name": p.get("name"), "status": p.get("status")} for p in self._get("/projects")]

    def project_topology(self, pid):
        if not _UUID.match(str(pid or "")):
            raise Gns3Error("invalid project id")
        name = next((p.get("name") for p in self._get("/projects") if p.get("project_id") == pid), "GNS3 project")
        return name, self._get(f"/projects/{pid}/nodes"), self._get(f"/projects/{pid}/links")
