"""
modules/spiderfoot_runner.py
Integrates with SpiderFoot's REST API to run automated OSINT scans.

GitHub : https://github.com/smicallef/spiderfoot
Install: git clone https://github.com/smicallef/spiderfoot.git
         pip3 install -r spiderfoot/requirements.txt
Run    : python3 sf.py -l 127.0.0.1:5001
"""
import requests
import time
import json
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from config import Config

# SpiderFoot scan type codes (subset of most useful)
TARGET_TYPE_CODES = {
    "email":    "EMAILADDR",
    "ip":       "IP_ADDRESS",
    "domain":   "INTERNET_NAME",
    "username": "USERNAME",
    "phone":    "PHONE_NUMBER",
}

# High-value SpiderFoot modules to enable per target type
MODULE_SETS = {
    "email": [
        "sfp_haveibeenpwned", "sfp_emailformat", "sfp_hunter",
        "sfp_gravatar", "sfp_hunterio", "sfp_fullcontact",
        "sfp_linkedin", "sfp_twitter", "sfp_instagram",
    ],
    "ip": [
        "sfp_shodan", "sfp_ipinfo", "sfp_abuseipdb",
        "sfp_whois", "sfp_geoip", "sfp_bgpview",
        "sfp_threatcrowd", "sfp_virustotal",
    ],
    "domain": [
        "sfp_whois", "sfp_ssl", "sfp_dns", "sfp_dnsresolve",
        "sfp_sublist3r", "sfp_virustotal", "sfp_shodan",
        "sfp_certspotter", "sfp_crt",
    ],
    "username": [
        "sfp_accounts", "sfp_github", "sfp_twitter",
        "sfp_linkedin", "sfp_instagram", "sfp_reddit",
    ],
    "phone": [
        "sfp_phone", "sfp_numverify", "sfp_whatsapp",
    ],
}

# ─── Public API ──────────────────────────────────────────────────────────────

def launch_spiderfoot(target: str, cfg: "Config") -> dict:
    """
    Create a SpiderFoot scan and optionally poll for results.
    Requires SpiderFoot running at cfg.spiderfoot_host.
    Returns scan metadata and (if complete) top findings.
    """
    host = cfg.spiderfoot_host.rstrip("/")
    target_type = _detect_sf_type(target)

    # 1. Create scan
    scan_id = _create_scan(host, target, target_type, cfg)
    if not scan_id or "error" in scan_id:
        return scan_id if isinstance(scan_id, dict) else {"error": scan_id}

    # 2. Poll until complete or timeout
    status = _poll_scan(host, scan_id, timeout=cfg.spiderfoot_scan_timeout)

    # 3. Fetch results
    results = _fetch_results(host, scan_id) if status == "FINISHED" else []

    return {
        "scan_id":     scan_id,
        "target":      target,
        "target_type": target_type,
        "status":      status,
        "results":     results[:100],   # cap at 100 items for readability
        "summary":     _summarise(results),
        "webui":       f"{host}/scaninfo/{scan_id}",
        "note": "Open the SpiderFoot web UI for full interactive graph view",
    }


# ─── SpiderFoot REST Helpers ─────────────────────────────────────────────────

def _detect_sf_type(target: str) -> str:
    import re
    if re.match(r"^[\w.+\-]+@[\w\-]+\.\w{2,}$", target):   return "EMAILADDR"
    if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", target):        return "IP_ADDRESS"
    if re.match(r"^\+?\d{7,15}$", target):                   return "PHONE_NUMBER"
    if re.match(r"^[a-zA-Z0-9][a-zA-Z0-9\-]+\.[a-zA-Z]{2,}$", target): return "INTERNET_NAME"
    return "USERNAME"

def _create_scan(host: str, target: str, target_type: str, cfg: "Config") -> str:
    """POST /api/v1/startscan — returns scan ID."""
    # Map target type to our module set key
    type_key_map = {"EMAILADDR":"email","IP_ADDRESS":"ip","INTERNET_NAME":"domain",
                    "USERNAME":"username","PHONE_NUMBER":"phone"}
    type_key = type_key_map.get(target_type, "domain")
    modules = ",".join(MODULE_SETS.get(type_key, []))

    try:
        resp = requests.post(
            f"{host}/api/v1/startscan",
            data={
                "scanname": f"osint-hub-{target[:30]}",
                "scantarget": target,
                "targettype": target_type,
                "modulelist": modules,
                "typelist": "",
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("id", data) if isinstance(data, dict) else str(data)

    except requests.exceptions.ConnectionError:
        return {
            "error": f"Cannot connect to SpiderFoot at {host}",
            "fix": "Start SpiderFoot with: python3 sf.py -l 127.0.0.1:5001",
            "url": "https://github.com/smicallef/spiderfoot",
        }
    except Exception as e:
        return {"error": str(e)}

def _poll_scan(host: str, scan_id: str, timeout: int = 300, interval: int = 10) -> str:
    """Poll scan status until FINISHED/ERROR or timeout. Returns final status string."""
    elapsed = 0
    while elapsed < timeout:
        try:
            resp = requests.get(f"{host}/api/v1/scanstatus/{scan_id}", timeout=15)
            status = resp.json().get("status", "UNKNOWN") if resp.ok else "UNKNOWN"
            if status in ("FINISHED", "ERROR", "ABORTED"):
                return status
        except Exception:
            pass
        time.sleep(interval)
        elapsed += interval
    return "TIMEOUT"

def _fetch_results(host: str, scan_id: str) -> list:
    """GET /api/v1/scaneventresults/{id}/ALL — return raw result rows."""
    try:
        resp = requests.get(f"{host}/api/v1/scaneventresults/{scan_id}/ALL", timeout=60)
        resp.raise_for_status()
        return resp.json() or []
    except Exception as e:
        return [{"error": str(e)}]

def _summarise(results: list) -> dict:
    """Count findings by type."""
    from collections import Counter
    if not results or not isinstance(results[0], (list, dict)):
        return {}
    counter = Counter()
    for row in results:
        if isinstance(row, list) and len(row) >= 4:
            counter[row[3]] += 1   # SpiderFoot result type is index 3
        elif isinstance(row, dict):
            counter[row.get("type", "UNKNOWN")] += 1
    return dict(counter.most_common(15))


# ─── CLI (standalone test) ───────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    from config import Config
    if len(sys.argv) < 2:
        print("Usage: python spiderfoot_runner.py <target>")
        sys.exit(1)

    cfg = Config()
    res = launch_spiderfoot(sys.argv[1], cfg)
    print(json.dumps(res, indent=2, default=str))
