#!/usr/bin/env python3
"""Post-build injector: TUI bar, quick access, Gengar, laptop status."""
import re
import sys
from pathlib import Path

STATUS_START = "<!-- blogarden-status:start -->"
STATUS_END = "<!-- blogarden-status:end -->"
BAR_START = "<!-- tui-bar:start -->"
BAR_END = "<!-- tui-bar:end -->"
SHORT_START = "<!-- tui-shortcuts:start -->"
SHORT_END = "<!-- tui-shortcuts:end -->"

# Quartz emits tiny <meta http-equiv="refresh"> stubs for case/alias URL
# variants. They have no <body>, so they cannot carry the footer badges.
REDIRECT_RE = re.compile(r"<meta[^>]+http-equiv=[\"']refresh[\"']", re.I)

TUI_BAR = f"""{BAR_START}
<header id="tui-bar">
  <div class="tui-path"><a href="/">~</a><span id="tui-path" class="tui-path-rest"></span></div>
  <div class="tui-filter"><span class="tui-label">filter</span><input id="tui-filter" type="text" placeholder="filter notes…" autocomplete="off" spellcheck="false"></div>
  <div class="tui-right">
    <div class="tui-visitor-wrap">
      <a href="/visitors" class="tui-visitors">visitors <span id="tui-visitor-mini">—</span></a>
      <div class="tui-pop"><div class="tui-pop-title">visitor stats</div><div id="tui-visitor-stats">loading…</div></div>
    </div>
    <a href="/tags/" class="tui-tags">tags</a>
  </div>
</header>
<script>
(function(){{
  var p = decodeURIComponent(location.pathname)
    .replace(/\\/index\\.html$/, "/")
    .replace(/^\\/index$/, "/")
    .replace(/\\/$/, "");
  if (p === "/") p = "";
  var pathEl = document.getElementById("tui-path");
  if (pathEl) pathEl.textContent = p;

  var input = document.getElementById("tui-filter");
  if (input) {{
    input.addEventListener("input", function(){{
      var q = input.value.trim().toLowerCase();
      var sel = ".recent-li, .explorer li, .tui-dirs a, article ul > li, .page-listing .section-li";
      document.querySelectorAll(sel).forEach(function(el){{
        var hit = !q || el.textContent.toLowerCase().indexOf(q) !== -1;
        el.classList.toggle("tui-hidden", !hit);
      }});
    }});
  }}

  function fmt(n) {{ return (n === undefined || n === null) ? "—" : Number(n).toLocaleString(); }}
  function render(s) {{
    var mini = document.getElementById("tui-visitor-mini");
    var pop = document.getElementById("tui-visitor-stats");
    var page = document.getElementById("visitor-page-stats");
    if (mini) mini.textContent = fmt(s.today && s.today.unique);
    var rows = '<table>'
      + '<tr><td>today</td><td>' + fmt(s.today && s.today.visits) + ' visits / ' + fmt(s.today && s.today.unique) + ' unique</td></tr>'
      + '<tr><td>total</td><td>' + fmt(s.total && s.total.visits) + ' visits / ' + fmt(s.total && s.total.unique) + ' unique</td></tr>'
      + '<tr><td>last</td><td>' + (s.last || '—') + '</td></tr>'
      + '</table>';
    if (pop) pop.innerHTML = rows;
    if (page) page.innerHTML = '<span class="tui-box-title">site stats</span>' + rows
      + '<p style="margin:.45rem 0 0;color:var(--gray)">updated ' + (s.updated || '—') + '</p>';
  }}
  function loadVisitors() {{
    fetch("/visitor-stats.json?ts=" + Date.now(), {{cache: "no-store"}})
      .then(function(r){{ if (!r.ok) throw new Error("stats"); return r.json(); }})
      .then(render)
      .catch(function(){{
        var mini = document.getElementById("tui-visitor-mini");
        var pop = document.getElementById("tui-visitor-stats");
        var page = document.getElementById("visitor-page-stats");
        if (mini) mini.textContent = "—";
        if (pop) pop.innerHTML = "unavailable";
        if (page) page.innerHTML = '<span class="tui-box-title">site stats</span>unavailable';
      }});
  }}
  function init() {{ loadVisitors(); setInterval(loadVisitors, 60000); }}
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
}})();
</script>
{BAR_END}"""

BADGES = """<!-- tui-badges:start -->
<div id="tui-badges">
  <a href="https://noskid.today" target="_blank" rel="noopener"><img src="/static/noskid-badge.svg" alt="NoSkid Verification" class="noskid-badge"></a>
  <img src="/static/gengar-badge.gif" alt="Gengar" class="gengar-badge">
  <a href="https://blinkies.cafe" target="_blank" rel="noopener"><img src="https://blinkies.cafe/b/display/blinkiesCafe-badge.gif" alt="blinkies.cafe | make your own blinkies!" class="blinkies-badge"></a>
  <a href="https://keepandroidopen.org/" target="_blank" rel="noopener"><img src="/static/altered-deal.png" alt="Keep Android Open" class="keepandroid-badge"></a>
</div>
<!-- tui-badges:end -->"""

SHORTCUTS = f"""{SHORT_START}
<nav class="tui-shortcuts">
  <div class="tui-box-title">quick access</div>
  <a href="/">~</a>
  <a href="/garden/">~/garden</a>
  <a href="/tools-resources/">~/tools-resources</a>
  <a href="/visitors">~/visitors</a>
</nav>
{SHORT_END}"""

TAIL = f"""{STATUS_START}
<style>
#laptop-status{{position:fixed;right:18px;bottom:18px;z-index:1000;display:flex;align-items:center;gap:7px;padding:5px 9px;border:1px solid var(--dark,#111);background:var(--light,#fff);color:var(--darkgray,#333);font:10px/1 var(--codeFont,monospace);letter-spacing:.1em;text-transform:uppercase;opacity:.9;pointer-events:none;user-select:none;border-radius:0}}
#laptop-status .dot{{width:6px;height:6px;border-radius:0;background:var(--gray,#9a9a9a);box-sizing:border-box}}
#laptop-status .dot.on{{background:var(--dark,#111)}}
#laptop-status .dot.off{{background:transparent;border:1px solid var(--gray,#9a9a9a)}}
#laptop-status[data-state="online"]{{color:var(--dark,#111)}}
</style>
<div id="laptop-status" data-state="unknown" role="status" aria-live="polite" title="Laptop status">
  <span class="dot off"></span><span class="label">checking…</span>
</div>
<script>
(function(){{
  var el = document.getElementById('laptop-status');
  if (!el) return;
  var dot = el.querySelector('.dot'), label = el.querySelector('.label');
  function set(online) {{
    el.dataset.state = online ? 'online' : 'offline';
    dot.className = 'dot ' + (online ? 'on' : 'off');
    label.textContent = online ? 'online' : 'offline';
    el.title = online ? 'Laptop is online' : 'Laptop is offline';
  }}
  function update() {{
    fetch('/laptop-status.json?ts=' + Date.now(), {{cache: 'no-store'}})
      .then(function(r){{ if (!r.ok) throw new Error('http'); return r.json(); }})
      .then(function(j){{
        var age = Math.floor(Date.now()/1000) - Number(j.last_seen || 0);
        set(age >= 0 && age < 180);
      }})
      .catch(function(){{ set(false); }});
  }}
  update();
  setInterval(update, 30000);
}})();
</script>
{STATUS_END}"""


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: blog_inject_status.py <public-dir>", file=sys.stderr)
        return 2
    root = Path(sys.argv[1])
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2

    status_re = re.compile(re.escape(STATUS_START) + r".*?" + re.escape(STATUS_END), re.S)
    bar_re = re.compile(re.escape(BAR_START) + r".*?" + re.escape(BAR_END), re.S)
    short_re = re.compile(re.escape(SHORT_START) + r".*?" + re.escape(SHORT_END), re.S)
    badge_re = re.compile(r"<!-- tui-badges:start -->.*?<!-- tui-badges:end -->", re.S)
    count = 0
    skipped = 0
    for page in root.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        if REDIRECT_RE.search(text) or "<body" not in text.lower():
            skipped += 1
            continue
        text = status_re.sub("", text)
        text = bar_re.sub("", text)
        text = short_re.sub("", text)
        text = badge_re.sub("", text)
        text = re.sub(r'<img id="gengar"[^>]*>', "", text)

        text = re.sub(
            r'<link rel="icon"[^>]*>',
            '<link rel="icon" type="image/png" href="/static/star.png?v=2">',
            text,
            count=1,
        )
        if 'href="/static/star.png' not in text and "</head>" in text:
            text = text.replace("</head>", '<link rel="icon" type="image/png" href="/static/star.png?v=2">\n</head>', 1)
        if "</footer>" in text:
            text = text.replace("</footer>", BADGES + "</footer>", 1)
        elif "</body>" in text:
            text = text.replace("</body>", BADGES + "</body>", 1)
        text = re.sub(r'<nav class="breadcrumb-container"[^>]*>.*?</nav>', "", text, flags=re.S)
        text = re.sub(r'(<body[^>]*>)', r"\1" + TUI_BAR, text, count=1)
        text = re.sub(
            r'(<h2 class="page-title">.*?</h2>)',
            r"\1" + SHORTCUTS,
            text,
            count=1,
            flags=re.S,
        )
        if "</body>" in text:
            text = text.replace("</body>", TAIL + "\n</body>", 1)
        else:
            text += "\n" + TAIL + "\n"
        page.write_text(text, encoding="utf-8")
        count += 1
    print(f"injected TUI chrome into {count} HTML files ({skipped} redirect stubs skipped)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
