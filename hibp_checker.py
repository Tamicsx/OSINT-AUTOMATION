"""
modules/hibp_checker.py
Queries the HaveIBeenPwned v3 API for breach and paste data.

Website: https://haveibeenpwned.com/
API Docs: https://haveibeenpwned.com/API/v3
API Key : Required (paid) — https://haveibeenpwned.com/API/Key
"""
import requests
import json
import time
from typing import Optional
from datetime import datetime

HIBP_BASE   = "https://haveibeenpwned.com/api/v3"
USER_AGENT  = "OSINT-Hub/1.0 (github.com/your-org/osint-hub)"

# ─── Public API ──────────────────────────────────────────────────────────────

def check_hibp(email: str, api_key: Optional[str] = None) -> dict:
    """
    Full HIBP check: breaches + pastes.
    Returns structured dict with exposure summary and recommendations.
    """
    if not api_key:
        return {
            "error": "HIBP_API_KEY required",
            "fix": "Set HIBP_API_KEY env var or pass --hibp-key flag",
            "url": "https://haveibeenpwned.com/API/Key",
            "note": "Alternatively, check manually at https://haveibeenpwned.com",
            "manual_url": f"https://haveibeenpwned.com/account/{email}",
        }

    headers = {
        "hibp-api-key": api_key,
        "user-agent":   USER_AGENT,
    }

    breaches = _get_breaches(email, headers)
    pastes   = _get_pastes(email, headers)

    return {
        "email":   email,
        "breaches": breaches,
        "pastes":   pastes,
        "summary":  _build_summary(email, breaches, pastes),
    }

# ─── API Calls ───────────────────────────────────────────────────────────────

def _get_breaches(email: str, headers: dict) -> list:
    try:
        resp = requests.get(
            f"{HIBP_BASE}/breachedaccount/{email}",
            params={"truncateResponse": "false"},
            headers=headers,
            timeout=30,
        )
        if resp.status_code == 404:  # Not found in any breach
            return []
        if resp.status_code == 429:  # Rate limited
            retry_after = int(resp.headers.get("retry-after", 2))
            time.sleep(retry_after)
            return _get_breaches(email, headers)
        resp.raise_for_status()
        return _format_breaches(resp.json())
    except requests.exceptions.RequestException as e:
        return [{"error": str(e)}]

def _get_pastes(email: str, headers: dict) -> list:
    try:
        resp = requests.get(
            f"{HIBP_BASE}/pasteaccount/{email}",
            headers=headers,
            timeout=30,
        )
        if resp.status_code == 404:
            return []
        if resp.status_code == 429:
            time.sleep(2)
            return _get_pastes(email, headers)
        resp.raise_for_status()
        return resp.json() or []
    except requests.exceptions.RequestException as e:
        return [{"error": str(e)}]

# ─── Formatters ──────────────────────────────────────────────────────────────

def _format_breaches(raw: list) -> list:
    """Normalise HIBP breach objects to a consistent schema."""
    out = []
    for b in raw:
        out.append({
            "name":          b.get("Name", ""),
            "domain":        b.get("Domain", ""),
            "breach_date":   b.get("BreachDate", ""),
            "added_date":    b.get("AddedDate", "")[:10] if b.get("AddedDate") else "",
            "pwn_count":     b.get("PwnCount", 0),
            "data_classes":  b.get("DataClasses", []),
            "is_verified":   b.get("IsVerified", False),
            "is_sensitive":  b.get("IsSensitive", False),
            "description":   _strip_html(b.get("Description", "")),
        })
    # Sort by breach date descending (most recent first)
    out.sort(key=lambda x: x["breach_date"], reverse=True)
    return out

def _strip_html(text: str) -> str:
    import re
    return re.sub(r"<[^>]+>", "", text).strip()

def _build_summary(email: str, breaches: list, pastes: list) -> dict:
    """High-level risk summary."""
    sensitive_breach = any(b.get("is_sensitive") for b in breaches if isinstance(b, dict))
    data_types = set()
    for b in breaches:
        if isinstance(b, dict):
            data_types.update(b.get("data_classes", []))

    # Simple risk score
    risk = "Low"
    if len(breaches) >= 5 or "Passwords" in data_types:
        risk = "High"
    elif len(breaches) >= 2 or "Email addresses" in data_types:
        risk = "Medium"

    return {
        "breach_count":   len(breaches),
        "paste_count":    len(pastes),
        "exposed_types":  sorted(data_types),
        "sensitive":      sensitive_breach,
        "risk_level":     risk,
        "recommendation": _recommend(risk, data_types),
        "check_url":      f"https://haveibeenpwned.com/account/{email}",
    }

def _recommend(risk: str, data_types: set) -> str:
    recs = []
    if "Passwords" in data_types:
        recs.append("Change passwords on all affected services immediately")
        recs.append("Enable 2FA everywhere — breach may include cracked hashes")
    if "Credit cards" in data_types:
        recs.append("Monitor financial accounts and consider card replacement")
    if risk in ("Medium", "High"):
        recs.append("Use a password manager and unique passwords per service")
        recs.append("Search dark web forums for active exploitation of this email")
    return "; ".join(recs) if recs else "Monitor for new breaches periodically"


# ─── CLI (standalone test) ───────────────────────────────────────────────────

if __name__ == "__main__":
    import sys, os
    if len(sys.argv) < 2:
        print("Usage: python hibp_checker.py <email> [api_key]")
        sys.exit(1)

    key = sys.argv[2] if len(sys.argv) > 2 else os.getenv("HIBP_API_KEY", "")
    result = check_hibp(sys.argv[1], key)
    print(json.dumps(result, indent=2, default=str))
