#!/usr/bin/env bash
# One-click Blogarden push (zenity wrapper around blog_push.sh).
set -u

LOG="$HOME/.local/state/blog-push/gui.log"
PUSH_LOG="$HOME/.local/state/blog-push/push.log"
mkdir -p "$(dirname "$LOG")"

( /home/timi/.local/bin/blog_push.sh >"$LOG" 2>&1; echo $? >"$LOG.rc" ) &
PID=$!

(
  while kill -0 "$PID" 2>/dev/null; do
    echo "# Building and pushing Blogarden..."
    sleep 1
  done
) | zenity --progress --pulsate --auto-close --no-cancel \
    --title="Blogarden" --text="Building and pushing..." --width=380 2>/dev/null || true

wait "$PID" 2>/dev/null || true
rc=$(cat "$LOG.rc" 2>/dev/null || echo 1)

if [ "$rc" = "0" ]; then
  notify-send "Blogarden" "Pushed to GitHub and blog.nros.me" 2>/dev/null || true
else
  zenity --error --title="Blogarden" --width=620 \
    --text="Push failed.\n\n$(tail -25 "$PUSH_LOG" 2>/dev/null)" 2>/dev/null || \
    notify-send "Blogarden" "Push failed — check ~/.local/state/blog-push/push.log" 2>/dev/null || true
fi

rm -f "$LOG" "$LOG.rc"
