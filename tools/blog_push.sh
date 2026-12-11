#!/usr/bin/env bash
# Build the Blogarden, deploy it to mos, commit content, push to GitHub.
# Usage: blog_push.sh [--auto]
set -euo pipefail

ROOT="/home/timi/Projects/garden"
STATE="$HOME/.local/state/blog-push"
LOG="$STATE/push.log"
LOCK="$STATE/lock"
mkdir -p "$STATE"

exec 9>"$LOCK"
if ! flock -n 9; then
  echo "blog_push is already running"
  exit 0
fi

AUTO=0
[ "${1:-}" = "--auto" ] && AUTO=1

log() { printf '%s %s\n' "$(date -Is)" "$*" >>"$LOG"; }
if [ -f "$LOG" ] && [ "$(stat -c%s "$LOG")" -gt 5242880 ]; then
  mv -f "$LOG" "$LOG.1"
fi

cd "$ROOT"

HASH=$(
  {
    find content -type f \
      ! -path '*/.obsidian/*' ! -path '*/.trash/*' \
      ! -path '*/private/*' ! -path '*/templates/*' -print0 \
      | sort -z | xargs -0 sha256sum
    sha256sum quartz.config.yaml package.json quartz/styles/custom.scss 2>/dev/null || true; find quartz/static -type f -print0 2>/dev/null | sort -z | xargs -0 sha256sum 2>/dev/null || true; find tools -type f ! -path '*/__pycache__/*' ! -name '*.pyc' -print0 2>/dev/null | sort -z | xargs -0 sha256sum 2>/dev/null || true
  } | sha256sum | awk '{print $1}'
)

if [ "$AUTO" -eq 1 ] && [ -f "$STATE/last-hash" ] && [ "$(cat "$STATE/last-hash")" = "$HASH" ]; then
  exit 0
fi

log "start auto=$AUTO hash=$HASH"

if [ ! -d node_modules ]; then
  log "node_modules missing; running npm ci"
  npm ci >>"$LOG" 2>&1
fi

# public/ is generated: start clean so deleted notes/images don't linger.
rm -rf public

if ! timeout 300 nice -n 10 ionice -c3 npx quartz build -d content -o public >>"$LOG" 2>&1; then
  log "BUILD FAILED"
  exit 1
fi
log "build ok"

python3 "$ROOT/tools/inject_tui.py" public >>"$LOG" 2>&1

# Fail closed: never deploy a build whose pages lost the footer badges.
if ! python3 - "$ROOT/public" >>"$LOG" 2>&1 <<'PY'
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
required = (
    "tui-badges:start",
    "noskid-badge.svg",
    "gengar-badge.gif",
    "blinkies.cafe",
    "altered-deal.png",
)
redirect_re = re.compile(r"<meta[^>]+http-equiv=[\"']refresh[\"']", re.I)
pages = list(root.rglob("*.html"))
bad = []
checked = 0
skipped = 0
for page in pages:
    text = page.read_text(encoding="utf-8", errors="ignore")
    # Redirect/alias stubs have no <body> and legitimately carry no badges.
    if redirect_re.search(text) or "<body" not in text.lower():
        skipped += 1
        continue
    checked += 1
    missing = [marker for marker in required if marker not in text]
    if missing:
        bad.append(f"{page.relative_to(root)}: missing {', '.join(missing)}")
if checked == 0:
    print("BADGE GUARD FAILED: no regular HTML pages found", file=sys.stderr)
    raise SystemExit(1)
if bad:
    print("BADGE GUARD FAILED:", file=sys.stderr)
    print("\n".join(bad), file=sys.stderr)
    raise SystemExit(1)
print(f"badge guard ok ({checked} pages, {skipped} redirect stubs skipped)")
PY
then
  log "BADGE GUARD FAILED"
  echo "Deploy aborted: footer badges are missing from the generated HTML." >&2
  exit 1
fi
log "badge guard ok"

ssh -o BatchMode=yes mos 'mkdir -p /mnt/NRO-Capricorn/appdata/blog/public' >>"$LOG" 2>&1
rsync -a --delete public/ mos:/mnt/NRO-Capricorn/appdata/blog/public/ >>"$LOG" 2>&1
ssh -o BatchMode=yes mos 'chmod -R a+rX /mnt/NRO-Capricorn/appdata/blog/public' >>"$LOG" 2>&1
log "site deployed to blog.nros.me"

# Keep the nested quartz-v5 checkout out of this repo's commits.
git reset -q -- quartz-v5 2>/dev/null || true

git config user.name >/dev/null 2>&1 || git config user.name "Grassism1d"
git config user.email >/dev/null 2>&1 || git config user.email "timiadeleye15@gmail.com"

git add -- content quartz.config.yaml package.json quartz/styles/custom.scss quartz/static tools 2>/dev/null || true
if ! git diff --cached --quiet -- content quartz.config.yaml package.json quartz/styles/custom.scss quartz/static tools; then
  if ! git commit --only -m "Blogarden: update $(date -Is)" -- content quartz.config.yaml package.json quartz/styles/custom.scss quartz/static tools >>"$LOG" 2>&1; then
    log "GIT COMMIT FAILED"
    exit 1
  fi
  log "git commit created"
fi

# Always push: this also flushes a commit left over from a previous failed push.
if GIT_TERMINAL_PROMPT=0 timeout 120 git push origin HEAD:v5 >>"$LOG" 2>&1; then
  log "github pushed"
else
  log "GITHUB PUSH FAILED"
  exit 1
fi

printf '%s\n' "$HASH" >"$STATE/last-hash"
log "done"
echo "Blogarden pushed to GitHub and blog.nros.me"
