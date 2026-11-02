#!/usr/bin/env bash
# One-liner installer for hook-guard
set -euo pipefail

echo "==> Installing hook-guard in editable mode..."
python3 -m pip install --upgrade pip
python3 -m pip install -e .

echo "==> Verifying installation of hook-guard..."
hook-guard --help >/dev/null

echo "==> Installation complete! Run 'hook-guard --help' to get started."
