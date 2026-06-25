"""
modules/sherlock_runner.py
Wraps the Sherlock CLI tool to hunt usernames across 400+ social networks.

GitHub : https://github.com/sherlock-project/sherlock
Install: pip3 install sherlock-project
Usage  : sherlock <username>
"""
import subprocess
import re
import json
from pathlib import Path
from typing import Optional

# ─── Public API ──────────────────────────────────────────────────────────────

def run_sherlock(username: str, output_file: Optional[str] = None) -> dict:
    """
    Run Sherlock against a username.
    Returns structured dict of found profiles.
    """
    result = _run_subprocess(username, output_file)
    if "error" in result:
        return result
    return _parse_output(result.get("raw", ""), username)


# ─── Subprocess ──────────────────────────────────────────────────────────────

def _run_subprocess(username: str, output_file: Optional[str] = None) -> dict:
    cmd = ["sherlock", username, "--print-found", "--no-color"]
    if output_file:
        cmd += ["--output", output_file]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
        )
        return {"raw": proc.stdout + proc.stderr, "returncode": proc.returncode}

    except FileNotFoundError:
        # Fallback: try python -m sherlock
        try:
            proc = subprocess.run(
                ["python3", "-m", "sherlock", username, "--print-found", "--no-color"],
                capture_output=True, text=True, timeout=300,
            )
            return {"raw": proc.stdout + proc.stderr, "returncode": proc.returncode}
        except FileNotFoundError:
            return {
                "error": "sherlock not installed",
                "fix": "pip3 install sherlock-project",
                "url": "https://github.com/sherlock-project/sherlock",
            }

    except subprocess.TimeoutExpired:
        return {"error": "Sherlock timed out (300s)", "username": username}
    except Exception as e:
        return {"error": str(e)}


# ─── Output Parser ───────────────────────────────────────────────────────────

# Matches: [+] SiteName: https://site.com/user
_FOUND_RE = re.compile(r"\[\+\]\s+(.+?):\s+(https?://\S+)")
# Matches total count summary line
_TOTAL_RE = re.compile(r"Total Websites Checked:\s+(\d+)", re.IGNORECASE)
_FOUND_TOTAL_RE = re.compile(r"Total Websites Username Detected On:\s+(\d+)", re.IGNORECASE)

def _parse_output(raw: str, username: str) -> dict:
    profiles = [
        {"site": m.group(1).strip(), "url": m.group(2).strip()}
        for m in _FOUND_RE.finditer(raw)
    ]
    total_checked = int(_TOTAL_RE.search(raw).group(1)) if _TOTAL_RE.search(raw) else None
    total_found   = int(_FOUND_TOTAL_RE.search(raw).group(1)) if _FOUND_TOTAL_RE.search(raw) else len(profiles)

    # Categorise by platform type (rough heuristic)
    social = ["twitter", "instagram", "facebook", "tiktok", "snapchat", "reddit", "youtube"]
    professional = ["linkedin", "github", "gitlab", "stackoverflow", "medium", "devto"]

    categorised = {
        "social_media":  [p for p in profiles if any(s in p["site"].lower() for s in social)],
        "professional":  [p for p in profiles if any(s in p["site"].lower() for s in professional)],
        "other":         [p for p in profiles if not any(s in p["site"].lower() for s in social+professional)],
    }

    return {
        "username":       username,
        "profiles":       profiles,
        "categorised":    categorised,
        "summary": {
            "found":          total_found,
            "total_checked":  total_checked,
        },
    }


# ─── CLI (standalone test) ───────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python sherlock_runner.py <username>")
        sys.exit(1)

    results = run_sherlock(sys.argv[1])
    print(json.dumps(results, indent=2))
