#!/usr/bin/env bash
# MOU Wake Service — user systemd unit
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
UNIT_DIR="$HOME/.config/systemd/user"
mkdir -p "$UNIT_DIR"
PY="$ROOT/.venv/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"

cat > "$UNIT_DIR/mou-wake.service" << UNIT
[Unit]
Description=MOU Wake Word Background Service
After=default.target

[Service]
Type=simple
WorkingDirectory=$ROOT
ExecStart=$PY -m mou --service run
Restart=on-failure
RestartSec=5
Environment=PYTHONPATH=$ROOT

[Install]
WantedBy=default.target
UNIT

systemctl --user daemon-reload
systemctl --user enable mou-wake.service
systemctl --user start mou-wake.service
echo "✓ systemd user service enabled + started"
echo "  status: systemctl --user status mou-wake"
echo "  stop:   systemctl --user stop mou-wake"
