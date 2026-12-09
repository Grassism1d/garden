#!/usr/bin/env bash
# Write a fresh heartbeat timestamp for the Blogarden online indicator.
set -u
ts=$(date +%s)
printf '{"last_seen":%s}\n' "$ts" | \
  ssh -o BatchMode=yes -o ConnectTimeout=5 mos \
    'cat > /mnt/NRO-Capricorn/appdata/blog/laptop-status.json.tmp && \
     mv /mnt/NRO-Capricorn/appdata/blog/laptop-status.json.tmp /mnt/NRO-Capricorn/appdata/blog/laptop-status.json && \
     chmod 644 /mnt/NRO-Capricorn/appdata/blog/laptop-status.json' \
    >/dev/null 2>&1 || true
