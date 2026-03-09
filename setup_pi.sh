#!/bin/bash
# Setup script for Raspberry Pi 4
# Run once: bash setup_pi.sh

set -e

echo "=== Podcast Intelligence — Raspberry Pi Setup ==="

# 1. Install system dependencies
echo "Installing system packages..."
sudo apt-get update -qq
sudo apt-get install -y python3-pip python3-venv ffmpeg

# 2. Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# 3. Install Python dependencies
echo "Installing Python packages..."
pip install --upgrade pip
pip install -r requirements.txt

# 4. Create .env from example if not present
if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "  ⚠️  Edit .env and add your GEMINI_API_KEY before running."
    echo ""
fi

# 5. Set up weekly cron job (runs every Sunday at 8am)
echo "Setting up cron job (weekly, Sunday 8am)..."

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CRON_CMD="0 8 * * 0 cd $SCRIPT_DIR && source .env && source venv/bin/activate && python main.py run >> logs/cron.log 2>&1"

# Create logs directory
mkdir -p logs

# Add to crontab if not already present
(crontab -l 2>/dev/null | grep -v "podcast-intelligence"; echo "$CRON_CMD") | crontab -

echo ""
echo "=== Setup complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit .env and set GEMINI_API_KEY=AIza-..."
echo "     (Get a free key at: https://aistudio.google.com/app/apikey)"
echo "  2. Edit config.yaml — set ntfy.topic to your private topic name"
echo "  3. Install ntfy on your phone: https://ntfy.sh"
echo "     Subscribe to: ntfy.sh/<your-topic>"
echo "  4. Test the setup:"
echo "     source .env && source venv/bin/activate"
echo "     python main.py run --dry-run      # See what's new"
echo "     python main.py run --limit 1      # Process 1 episode as a test"
echo ""
echo "Cron job scheduled: every Sunday at 8:00 AM"
echo "Logs: $SCRIPT_DIR/logs/cron.log"
echo ""
