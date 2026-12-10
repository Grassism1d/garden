# Blogarden tools

## Golden rule: edit `content/`, never `public/`

`public/` (including `public/index.html`) is **generated** by `npx quartz build`.
Any direct HTML edit there is wiped on the next build, which is why hand-added
badges used to disappear. Make changes in `content/`, `quartz/styles/custom.scss`,
or `tools/inject_tui.py` instead, then run `blog_push.sh`.

## Writing and images in Obsidian

Open `content/` as the Obsidian vault. It is already configured
(`content/.obsidian/app.json`) to:

- save pasted/dragged images to `content/attachments/`
- insert Markdown links (`![alt](attachments/file.png)`), not wikilinks
- use shortest-path links

So drag a photo into a note, or paste it, and it is stored in
`content/attachments/` and published at `/attachments/file.png`. External links
pasted into a note work unchanged. No badge editing is needed: badges are
attached to every page automatically by `inject_tui.py`.

## Tools

- **inject_tui.py** — post-build TUI chrome. The `BADGES` constant contains the
  footer badges: `noskid-badge.svg`, the tiny animated `gengar-badge.gif`,
  the blinkies.cafe badge, and `altered-deal.png` (Keep Android Open). It also
  injects the top path/filter/visitors bar, quick access, laptop status, and
  star favicon.
- **blog_push.sh** — builds Quartz, injects the TUI chrome, **verifies every
  generated HTML page still contains the footer badges (aborts the deploy if
  not)**, rsyncs `public/` to `mos`, commits content/config/tools/static, and
  pushes to GitHub.
- **blog_heartbeat.sh** — writes the laptop heartbeat used by the online pill.
- **blog_push_gui.sh** — zenity wrapper for the Push Blogarden action.

Badge assets live in `quartz/static/`:
`noskid-badge.svg`, `gengar-badge.gif`, `altered-deal.png`, `star.png`.
The NoSkid service badge endpoint returns a 404 graphic for this site, so the
local monochrome NoSkid badge links to https://noskid.today instead.

## If a badge ever disappears

1. Do **not** edit `public/*.html`.
2. Check `tools/inject_tui.py` → `BADGES` and the assets in `quartz/static/`.
3. Run `blog_push.sh`. The badge guard will refuse to deploy if any page is
   missing a badge, and the TUI chrome is re-injected on every build.
