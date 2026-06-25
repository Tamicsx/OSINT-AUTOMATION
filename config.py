"""
config.py — OSINT Hub configuration
API keys are loaded from environment variables or passed explicitly.
"""
import os
from dataclasses import dataclass, field

@dataclass
class Config:
    # API Keys (set via environment variables or CLI flags)
    hibp_api_key:     str = field(default_factory=lambda: os.getenv("HIBP_API_KEY", ""))
    shodan_api_key:   str = field(default_factory=lambda: os.getenv("SHODAN_API_KEY", ""))
    virustotal_key:   str = field(default_factory=lambda: os.getenv("VIRUSTOTAL_API_KEY", ""))
    hunter_api_key:   str = field(default_factory=lambda: os.getenv("HUNTER_API_KEY", ""))

    # SpiderFoot
    spiderfoot_host:  str = field(default_factory=lambda: os.getenv("SF_HOST", "http://127.0.0.1:5001"))
    spiderfoot_scan_timeout: int = 300   # seconds to wait for SpiderFoot scan

    # Behaviour
    open_browser:     bool = True        # Auto-open web tools
    request_timeout:  int  = 30          # HTTP request timeout (seconds)
    max_retries:      int  = 3           # HTTP retry attempts

    # Output
    output_dir:       str = field(default_factory=lambda: os.getenv("OSINT_OUTPUT_DIR", "./reports"))

    def validate(self) -> list[str]:
        """Return list of warnings about missing optional keys."""
        warnings = []
        if not self.hibp_api_key:
            warnings.append("HIBP_API_KEY not set — breach lookup will be limited")
        if not self.shodan_api_key:
            warnings.append("SHODAN_API_KEY not set — SpiderFoot Shodan module disabled")
        return warnings
