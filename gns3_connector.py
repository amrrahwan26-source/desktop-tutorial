"""Isolated, READ-ONLY GNS3 connector (documented GNS3 v2 REST API).
Nothing here is assumed: capabilities are read from /v2/version and each node's
own fields; absent data is reported as unavailable, never invented."""
import os
import requests

TIMEOUT = 5
NODE_MAP = {"vpcs": "pc", "ethernet_switch": "switch", "dynamips": "router", "iou": "router", "qemu": None, "docker": None}


class ConnectorError(Exception):
    pass


def _cfg():
    url = os.getenv("GNS3_URL", "").rstrip("/")
    return url, (os.getenv("GNS3_USER"), os.getenv("GNS3_PASSWORD")) if os.getenv("GNS3_USER") else None


def _get(path):
    url, auth = _cfg()
    if not url: raise ConnectorError("GNS3 is not configured (set GNS3_URL)")
    try:
        r = requests.get(f"{url}/v2{path}", auth=auth, timeout=TIMEOUT); r.raise_for_status(); return r.json()
    except requests.RequestException as e:
        raise ConnectorError(f"GNS3 request failed: {type(e).__name__}")


def status():
    url, _ = _cfg()
    if not url: return {"state": "not_configured", "connected": False}
    try:
        v = _get("/version"); return {"state": "connected", "connected": True, "version": v.get("version")}
    except ConnectorError as e:
        return {"state": "unreachable", "connected": False, "detail": str(e)}


def list_projects():
    return [{"id": p["project_id"], "name": p["name"], "status": p.get("status")} for p in _get("/projects")]


def read_topology(pid):
    """Map GNS3 nodes/links to the app model. Interface IPs are NOT readable from GNS3's API."""
    nodes, links = _get(f"/projects/{pid}/nodes"), _get(f"/projects/{pid}/links")
    idx, devices = {}, []
    for k, n in enumerate(nodes, 1):
        idx[n["node_id"]] = k
        devices.append({"id": k, "name": n["name"], "type": NODE_MAP.get(n["node_type"]) or "pc",
                        "gns3_node_type": n["node_type"], "mapped": NODE_MAP.get(n["node_type"]) is not None,
                        "status": "up" if n.get("status") == "started" else "down",
                        "x": n.get("x", 0), "y": n.get("y", 0), "interfaces": [],
                        "config_available": False})
    out = [{"id": k, "a": idx[l["nodes"][0]["node_id"]], "b": idx[l["nodes"][1]["node_id"]]}
           for k, l in enumerate(links, 1) if len(l.get("nodes", [])) == 2]
    return {"devices": devices, "links": out, "note": "IP configuration is not exposed by the GNS3 API; add it manually or via a console/SSH connector."}
