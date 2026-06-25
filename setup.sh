#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════
# OSINT Hub — One-Command Setup Script
# Usage: chmod +x setup.sh && ./setup.sh
# ═══════════════════════════════════════════════════════════
set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${CYAN}"
echo "  ╔═══════════════════════════════════════╗"
echo "  ║         OSINT HUB  SETUP              ║"
echo "  ║  Holehe · Sherlock · SpiderFoot        ║"
echo "  ╚═══════════════════════════════════════╝"
echo -e "${NC}"

# ── Check Python ───────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    echo -e "${RED}[ERROR] Python 3 is required but not installed.${NC}"
    exit 1
fi
PY_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo -e "${GREEN}[✓] Python ${PY_VER} found${NC}"

# ── Virtual Environment ────────────────────────────────────
if [ ! -d "venv" ]; then
    echo -e "${CYAN}[*] Creating virtual environment...${NC}"
    python3 -m venv venv
fi
source venv/bin/activate
echo -e "${GREEN}[✓] Virtual environment active${NC}"

# ── Core Dependencies ──────────────────────────────────────
echo -e "${CYAN}[*] Installing core Python packages...${NC}"
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt
echo -e "${GREEN}[✓] Core packages installed${NC}"

# ── Holehe ────────────────────────────────────────────────
echo -e "${CYAN}[*] Installing Holehe...${NC}"
pip install --quiet holehe
echo -e "${GREEN}[✓] Holehe installed${NC}"

# ── Sherlock ──────────────────────────────────────────────
echo -e "${CYAN}[*] Installing Sherlock...${NC}"
pip install --quiet sherlock-project
echo -e "${GREEN}[✓] Sherlock installed${NC}"

# ── SpiderFoot ────────────────────────────────────────────
if [ ! -d "spiderfoot" ]; then
    echo -e "${CYAN}[*] Cloning SpiderFoot...${NC}"
    git clone --quiet https://github.com/smicallef/spiderfoot.git
    echo -e "${CYAN}[*] Installing SpiderFoot dependencies...${NC}"
    pip install --quiet -r spiderfoot/requirements.txt
    echo -e "${GREEN}[✓] SpiderFoot installed${NC}"
else
    echo -e "${YELLOW}[~] SpiderFoot directory already exists, skipping clone${NC}"
fi

# ── Reports Directory ──────────────────────────────────────
mkdir -p reports
echo -e "${GREEN}[✓] Reports directory created${NC}"

# ── API Keys Setup ─────────────────────────────────────────
ENV_FILE=".env"
if [ ! -f "$ENV_FILE" ]; then
    cat > "$ENV_FILE" <<'EOF'
# OSINT Hub — API Keys
# Fill in your keys below, then: source .env

HIBP_API_KEY=""           # https://haveibeenpwned.com/API/Key  (paid)
SHODAN_API_KEY=""         # https://account.shodan.io/          (free tier)
VIRUSTOTAL_API_KEY=""     # https://www.virustotal.com/gui/my-apikey (free)
HUNTER_API_KEY=""         # https://hunter.io/api               (free tier)
EOF
    echo -e "${GREEN}[✓] Created .env file — add your API keys there${NC}"
else
    echo -e "${YELLOW}[~] .env already exists${NC}"
fi

# ── Done ───────────────────────────────────────────────────
echo ""
echo -e "${GREEN}═══════════════════════════════════════════${NC}"
echo -e "${GREEN}  Setup complete! Quick start commands:${NC}"
echo -e "${GREEN}═══════════════════════════════════════════${NC}"
echo ""
echo -e "  ${CYAN}# Activate environment${NC}"
echo -e "  source venv/bin/activate"
echo ""
echo -e "  ${CYAN}# Investigate an email address${NC}"
echo -e "  python3 osint_hub.py target@example.com"
echo ""
echo -e "  ${CYAN}# Investigate a username${NC}"
echo -e "  python3 osint_hub.py johndoe -t username"
echo ""
echo -e "  ${CYAN}# Launch SpiderFoot Web UI (then visit http://127.0.0.1:5001)${NC}"
echo -e "  python3 spiderfoot/sf.py -l 127.0.0.1:5001"
echo ""
echo -e "  ${CYAN}# Add API keys (edit then source)${NC}"
echo -e "  nano .env && source .env"
echo ""
