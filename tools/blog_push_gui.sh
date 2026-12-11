#!/usr/bin/env bash
# Compatibility launcher: opens the Blogarden control panel.
set -u
exec python3 /home/timi/Projects/garden/tools/blogarden_gui.py "$@"
