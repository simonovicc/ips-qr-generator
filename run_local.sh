#!/usr/bin/env zsh

set -euo pipefail

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Nedostaje .venv. Pokreni:" >&2
  echo "python3 -m venv .venv" >&2
  echo "source .venv/bin/activate" >&2
  echo "pip install -r requirements.txt" >&2
  exit 1
fi

source .venv/bin/activate

PORT="${PORT:-5001}"
export PORT
export FLASK_DEBUG="${FLASK_DEBUG:-1}"

echo "Pokrecem lokalni server na http://127.0.0.1:${PORT}"
python app.py
