"""
modules/holehe_runner.py
Wraps the Holehe CLI tool to check if an email is registered on 120+ websites.

GitHub : https://github.com/megadose/holehe
Install: pip install holehe
Usage  : holehe target@example.com
"""
import subprocess
import json
import re
from typing import Optional

# ─── Public API ──────────────────────────────────────────────────────────────

def run_holehe(email: str) -> dict:
    """
    Run holehe against an email address.
    Returns a structured dict with registered accounts and metadata.
    """
    result = _run_subprocess(email)
    if "error" in result:
        return result
    return _parse_output(result.get("raw", ""), email)


# ─── Subprocess ──────────────────────────────────────────────────────────────

def _run_subprocess(email: str) -> dict:
    """Execute holehe as a subprocess and return raw output."""
    try:
        proc = subprocess.run(
            ["holehe", email, "--only-used"],
            capture_output=True,
            text=True,
            timeout=180,
        )
        return {"raw": proc.stdout + proc.stderr, "returncode": proc.returncode}

    except FileNotFoundError:
        return {
            "error": "holehe not installed",
            "fix": "pip install holehe",
            "url": "https://github.com/megadose/holehe",
        }
    except subprocess.TimeoutExpired:
        return {"error": "holehe timed out (180s)", "email": email}
    except Exception as e:
        return {"error": str(e)}


# ─── Output Parser ───────────────────────────────────────────────────────────

_REGISTERED_RE   = re.compile(r"\[✔\]\s+(\S+)")
_UNREGISTERED_RE = re.compile(r"\[✘\]\s+(\S+)")
_RATELIMIT_RE    = re.compile(r"\[~\]\s+(\S+)")

def _parse_output(raw: str, email: str) -> dict:
    """Parse holehe's terminal output into structured data."""
    registered   = _REGISTERED_RE.findall(raw)
    unregistered = _UNREGISTERED_RE.findall(raw)
    rate_limited = _RATELIMIT_RE.findall(raw)

    return {
        "email":        email,
        "registered":   registered,
        "not_found":    unregistered,
        "rate_limited": rate_limited,
        "summary": {
            "total_registered": len(registered),
            "total_checked":    len(registered) + len(unregistered) + len(rate_limited),
        },
        "sites": [
            {"site": s, "status": "registered"} for s in registered
        ] + [
            {"site": s, "status": "rate_limited"} for s in rate_limited
        ],
    }


# ─── CLI (standalone test) ───────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python holehe_runner.py <email>")
        sys.exit(1)

    results = run_holehe(sys.argv[1])
    print(json.dumps(results, indent=2))
