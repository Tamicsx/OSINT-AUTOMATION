# OSINT Hub 🔍

Unified intelligence automation platform linking the most powerful open-source and commercial OSINT tools into a single command-line workflow with HTML reporting.

---

## Integrated Tools

### CLI / Open Source (GitHub)
| Tool | Target | GitHub |
|------|--------|--------|
| **Holehe** | Email → registered accounts on 120+ sites | https://github.com/megadose/holehe |
| **Sherlock** | Username → social media profiles on 400+ platforms | https://github.com/sherlock-project/sherlock |
| **SpiderFoot** | Any target → full OSINT graph (200+ sources) | https://github.com/smicallef/spiderfoot |

### Web Services
| Tool | Purpose | URL |
|------|---------|-----|
| **HaveIBeenPwned** | Email → data breach history | https://haveibeenpwned.com/ |
| **Epieos** | Email → Google/Apple ID pivot | https://epieos.com/ |
| **Overpass Turbo** | Geospatial OpenStreetMap queries | https://overpass-turbo.eu/ |
| **Hunch.ly** | Automated web capture & evidence archiving | https://hunch.ly/ |

### Commercial / Enterprise
| Tool | Purpose | URL |
|------|---------|-----|
| **Magnet GrayKey** | Mobile device passcode bypass & extraction | https://www.magnetforensics.com/products/magnet-graykey/ |
| **Cellebrite UFED** | Full mobile forensics & digital intelligence | https://cellebrite.com/en/home/ |

---

## Quick Start

```bash
# 1. Clone and setup
git clone <this-repo>
cd osint-hub
chmod +x setup.sh && ./setup.sh

# 2. Activate environment
source venv/bin/activate

# 3. Add API keys (optional but recommended)
cp .env.example .env && nano .env && source .env

# 4. Run an investigation
python3 osint_hub.py target@example.com
python3 osint_hub.py johndoe123
python3 osint_hub.py 192.168.1.1
python3 osint_hub.py example.com
```

---

## Installation

### Prerequisites
- Python 3.8+
- git
- pip3

### Manual Installation

```bash
# Holehe
pip install holehe

# Sherlock
pip3 install sherlock-project

# SpiderFoot
git clone https://github.com/smicallef/spiderfoot.git
pip3 install -r spiderfoot/requirements.txt

# OSINT Hub
pip install -r requirements.txt
```

---

## Usage

```
usage: osint_hub.py [-h] [-t TYPE] [--tools TOOLS] [--output OUTPUT]
                    [--hibp-key KEY] [--sf-host HOST] [--no-browser] [--json]
                    target

positional arguments:
  target                Target: email, username, IP, domain, or phone

options:
  -t, --type            Force target type: email|username|ip|domain|phone
  --tools               Specific tools: holehe sherlock spiderfoot hibp epieos overpass hunchly
  --output              Report file path (default: osint_report.html)
  --hibp-key            HaveIBeenPwned API v3 key
  --sf-host             SpiderFoot host (default: http://127.0.0.1:5001)
  --no-browser          Don't auto-open web tools
  --json                Output raw JSON only
```

### Examples

```bash
# Full email investigation
python3 osint_hub.py target@gmail.com

# Username with only selected tools
python3 osint_hub.py johndoe --tools sherlock spiderfoot

# IP address recon (SpiderFoot required)
python3 osint_hub.py 45.33.32.156 -t ip

# Domain recon, save report
python3 osint_hub.py example.com --output reports/example_com.html

# With HIBP key
python3 osint_hub.py user@example.com --hibp-key YOUR_KEY_HERE

# JSON output for piping
python3 osint_hub.py user@example.com --json | jq '.data.holehe.registered'
```

---

## SpiderFoot Web UI

SpiderFoot has a full web interface with graph visualization:

```bash
# Start SpiderFoot
python3 spiderfoot/sf.py -l 127.0.0.1:5001

# Open browser
open http://127.0.0.1:5001
```

The OSINT Hub integration automatically creates scans via SpiderFoot's REST API and embeds the scan link in the HTML report.

---

## API Keys

Store keys in `.env` (never commit this file):

```bash
export HIBP_API_KEY="your_key"          # haveibeenpwned.com/API/Key (paid)
export SHODAN_API_KEY="your_key"        # account.shodan.io (free tier available)
export VIRUSTOTAL_API_KEY="your_key"    # virustotal.com (free)
export HUNTER_API_KEY="your_key"        # hunter.io (free tier)
```

Then: `source .env`

---

## Output

All investigations generate a self-contained HTML report at `osint_report.html` (or `--output` path) containing:

- **Holehe**: Registered accounts table
- **Sherlock**: Found profiles with direct links  
- **HaveIBeenPwned**: Breach timeline, exposed data types, risk assessment
- **SpiderFoot**: Finding summary + link to interactive graph
- All timestamps, metadata, and tool output in one file

---

## Project Structure

```
osint-hub/
├── osint_hub.py              # Main CLI entry point
├── config.py                 # Configuration & API keys
├── requirements.txt          # Python dependencies
├── setup.sh                  # One-command installer
├── .env                      # Your API keys (not committed)
├── modules/
│   ├── holehe_runner.py      # Holehe subprocess wrapper
│   ├── sherlock_runner.py    # Sherlock subprocess wrapper
│   ├── spiderfoot_runner.py  # SpiderFoot REST API client
│   ├── hibp_checker.py       # HaveIBeenPwned v3 API client
│   └── report_generator.py   # HTML report builder
├── spiderfoot/               # SpiderFoot (cloned by setup.sh)
└── reports/                  # Generated investigation reports
```

---

## Legal Notice

This tool is for **authorised investigations only**. OSINT techniques must comply with applicable laws (GDPR, CFAA, local regulations). Always obtain proper authorisation before investigating third-party targets. The authors accept no liability for misuse.
