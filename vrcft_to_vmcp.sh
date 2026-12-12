set -e

# Resolve the directory where this script lives (even when clicked from a file manager)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Auto-create venv and install dependencies if .venv doesn't exist yet
if [ ! -d ".venv" ]; then
    echo "[*] Creating virtual environment..."
    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
fi

# Run the bridge and forward any arguments (e.g., --print)
exec .venv/bin/python vrcft_to_vmcp.py "$@"
