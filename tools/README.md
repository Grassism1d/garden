# Blogarden tools

- **inject_tui.py** — post-build TUI chrome. The `BADGES` constant contains the
  footer badges: `noskid-badge.svg`, the tiny animated `gengar-badge.gif`, and
  the blinkies.cafe badge. It also injects the top path/filter/visitors bar,
  quick access, laptop status, and star favicon.
- **blog_push.sh** — builds Quartz, injects the TUI chrome, rsyncs `public/`
  to `mos`, commits content/config/tools/static, and pushes to GitHub.
- **blog_heartbeat.sh** — writes the laptop heartbeat used by the online pill.
- **blog_push_gui.sh** — zenity wrapper for the Push Blogarden action.

Badge assets live in `quartz/static/`:
`noskid-badge.svg`, `gengar-badge.gif`, `star.png`.
The NoSkid service badge endpoint returns a 404 graphic for this site, so the
local monochrome NoSkid badge links to https://noskid.today instead.
