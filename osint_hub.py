#!/usr/bin/env python3
"""
OSINT Hub - Unified Intelligence Automation Platform
Integrates: Holehe · Sherlock · SpiderFoot · HaveIBeenPwned · Epieos · Overpass Turbo · Hunch.ly
"""

import argparse
import sys
import re
import json
import webbrowser
from datetime import datetime
from pathlib import Path

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("[WARNING] rich not installed. Run: pip install rich")

from config import Config
from modules.holehe_runner import run_holehe
from modules.sherlock_runner import run_sherlock
from modules.spiderfoot_runner import launch_spiderfoot
from modules.hibp_checker import check_hibp
from modules.report_generator import generate_html_report

console = Console() if RICH_AVAILABLE else None

# ─── Target Type Auto-Detection ──────────────────────────────────────────────

PATTERNS = {
    "email":    r"^[\w.+\-]+@[\w\-]+\.\w{2,}$",
    "ip":       r"^\d{1,3}(\.\d{1,3}){3}(/\d{1,2})?$",
    "phone":    r"^(\+?\d{7,15})$",
    "domain":   r"^([a-zA-Z0-9][a-zA-Z0-9\-]{1,61}[a-zA-Z0-9])\.[a-zA-Z]{2,}$",
    "username": r"^[a-zA-Z0-9_.\-]{3,32}$",
}

TOOL_MAP = {
    "email":    ["holehe", "hibp", "epieos", "spiderfoot"],
    "username": ["sherlock", "spiderfoot"],
    "ip":       ["spiderfoot", "overpass"],
    "domain":   ["spiderfoot"],
    "phone":    ["spiderfoot", "cellebrite"],
}

WEB_TOOLS = {
    "epieos":     "https://epieos.com/",
    "overpass":   "https://overpass-turbo.eu/",
    "hunchly":    "https://hunch.ly/",
    "cellebrite": "https://cellebrite.com/en/home/",
    "graykey":    "https://www.magnetforensics.com/products/magnet-graykey/",
}

def detect_type(target: str) -> str:
    for kind, pattern in PATTERNS.items():
        if re.match(pattern, target.strip()):
            return kind
    return "username"

# ─── Display Helpers ─────────────────────────────────────────────────────────

def banner():
    if not RICH_AVAILABLE:
        print("\n=== OSINT HUB ===\n")
        return
    console.print(Panel.fit(
        "[bold cyan]OSINT HUB[/] — Unified Intelligence Platform\n"
        "[dim]Holehe · Sherlock · SpiderFoot · HIBP · Epieos · Overpass · Hunch.ly[/]",
        border_style="cyan"
    ))

def print_results(results: dict):
    if not RICH_AVAILABLE:
        print(json.dumps(results, indent=2))
        return

    for tool, data in results.items():
        if not data:
            continue
        table = Table(title=f"[bold]{tool.upper()}[/]", box=box.ROUNDED, border_style="dim")
        if isinstance(data, list) and data:
            if isinstance(data[0], dict):
                for key in data[0]:
                    table.add_column(key.title(), style="cyan")
                for row in data:
                    table.add_row(*[str(v) for v in row.values()])
            else:
                table.add_column("Result")
                for item in data:
                    table.add_row(str(item))
        elif isinstance(data, dict):
            table.add_column("Key"); table.add_column("Value")
            for k, v in data.items():
                table.add_row(str(k), str(v))
        console.print(table)

# ─── Main Investigation Logic ─────────────────────────────────────────────────

def run_investigation(target: str, target_type: str, tools: list, cfg: Config) -> dict:
    results = {"target": target, "type": target_type, "timestamp": datetime.now().isoformat(), "data": {}}
    
    def run_with_status(name, fn):
        if RICH_AVAILABLE:
            with Progress(SpinnerColumn(), TextColumn(f"[cyan]{name}[/] scanning..."), transient=True) as p:
                p.add_task("", total=None)
                return fn()
        else:
            print(f"[*] Running {name}...")
            return fn()

    if "holehe" in tools and target_type == "email":
        results["data"]["holehe"] = run_with_status("Holehe", lambda: run_holehe(target))

    if "sherlock" in tools and target_type == "username":
        results["data"]["sherlock"] = run_with_status("Sherlock", lambda: run_sherlock(target))

    if "hibp" in tools and target_type == "email":
        results["data"]["hibp"] = run_with_status("HaveIBeenPwned", lambda: check_hibp(target, cfg.hibp_api_key))

    if "spiderfoot" in tools:
        results["data"]["spiderfoot"] = run_with_status("SpiderFoot", lambda: launch_spiderfoot(target, cfg))

    # Open web tools automatically
    web_tool_names = {"epieos", "overpass", "hunchly", "cellebrite", "graykey"}
    for t in tools:
        if t in web_tool_names and t in WEB_TOOLS:
            url = WEB_TOOLS[t]
            if RICH_AVAILABLE:
                console.print(f"  [green]→[/] Opening [link={url}]{t}[/link]")
            else:
                print(f"  → Opening {t}: {url}")
            webbrowser.open(url)

    return results

# ─── Entrypoint ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="OSINT Hub — Unified Intelligence Automation",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("target", help="Target: email, username, IP, domain, or phone number")
    parser.add_argument("-t", "--type", choices=list(PATTERNS.keys()),
                        help="Target type (auto-detected if omitted)")
    parser.add_argument("--tools", nargs="+",
                        choices=["holehe","sherlock","spiderfoot","hibp","epieos","overpass","hunchly","graykey","cellebrite"],
                        help="Specific tools to run (default: auto-select by target type)")
    parser.add_argument("--output", default="osint_report.html", help="Report output path (default: osint_report.html)")
    parser.add_argument("--hibp-key", help="HaveIBeenPwned v3 API key")
    parser.add_argument("--sf-host", default="http://127.0.0.1:5001", help="SpiderFoot host (default: http://127.0.0.1:5001)")
    parser.add_argument("--no-browser", action="store_true", help="Don't auto-open web tools")
    parser.add_argument("--json", dest="json_out", action="store_true", help="Output results as JSON only")
    args = parser.parse_args()

    banner()

    cfg = Config(
        hibp_api_key=args.hibp_key or "",
        spiderfoot_host=args.sf_host,
        open_browser=not args.no_browser,
    )

    target_type = args.type or detect_type(args.target)
    tools = args.tools or TOOL_MAP.get(target_type, ["spiderfoot"])

    if RICH_AVAILABLE:
        console.print(f"\n[bold]Target:[/] [cyan]{args.target}[/]  [bold]Type:[/] [yellow]{target_type}[/]")
        console.print(f"[bold]Tools:[/] {', '.join(tools)}\n")

    results = run_investigation(args.target, target_type, tools, cfg)

    print_results(results["data"])

    if args.json_out:
        print(json.dumps(results, indent=2, default=str))
        sys.exit(0)

    report_path = Path(args.output)
    generate_html_report(results, str(report_path))

    if RICH_AVAILABLE:
        console.print(f"\n[green]✓[/] Report saved → [link=file://{report_path.absolute()}]{report_path}[/link]")
    else:
        print(f"\n[+] Report saved: {report_path}")

    if cfg.open_browser:
        webbrowser.open(f"file://{report_path.absolute()}")


if __name__ == "__main__":
    main()
