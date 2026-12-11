#!/usr/bin/env python3
"""Blogarden control panel.

A small GTK3 app for the things that used to require a terminal:
publish, open the notes/CSS folders, preview locally, and inspect status.
"""
from __future__ import annotations

import os
import shlex
import subprocess
import sys
import threading
from datetime import datetime

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

HOME = os.path.expanduser("~")
REPO = "/home/timi/Projects/garden"
PUSH_SCRIPT = os.path.join(HOME, ".local/bin/blog_push.sh")
PUSH_LOG = os.path.join(HOME, ".local/state/blog-push/push.log")
CSS_FILE = os.path.join(REPO, "quartz/styles/custom.scss")
CSS_DIR = os.path.join(REPO, "quartz/styles")
CONTENT_DIR = os.path.join(REPO, "content")
TOOLS_DIR = os.path.join(REPO, "tools")
SITE_URL = "https://blog.nros.me"
GITHUB_URL = "https://github.com/Grassism1d/garden"

APP_CSS = b"""
* { font-family: "IBM Plex Mono", "DejaVu Sans Mono", monospace; }
window, .background { background-color: #0b0b0b; color: #f2f2f2; }
.dim { color: #9a9a9a; }
.title { font-size: 26px; font-weight: 700; letter-spacing: -1px; }
.subtitle { color: #9a9a9a; font-size: 11px; }
.card { border: 1px solid #f2f2f2; padding: 8px; }
.card label { font-size: 10px; }
.key { color: #9a9a9a; }
.value { color: #f2f2f2; }
button {
  background-image: none;
  background-color: #0b0b0b;
  color: #f2f2f2;
  border: 1px solid #f2f2f2;
  border-radius: 0;
  padding: 8px 10px;
  font-size: 11px;
  box-shadow: none;
  text-shadow: none;
}
button:hover { background-color: #f2f2f2; color: #0b0b0b; }
button:active { background-color: #9a9a9a; color: #0b0b0b; }
button:disabled { color: #555555; border-color: #555555; }
button.primary { font-weight: 700; }
spinner { color: #f2f2f2; }
"""


def run(*args: str, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=REPO,
        capture_output=True,
        text=True,
        check=check,
    )


def open_path(path: str) -> None:
    subprocess.Popen(
        ["xdg-open", path],
        cwd=REPO,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def open_url(url: str) -> None:
    subprocess.Popen(
        ["xdg-open", url],
        cwd=REPO,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def tail(path: str, lines: int = 60) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return "".join(handle.readlines()[-lines:])
    except FileNotFoundError:
        return "(no log yet)"


class Blogarden(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(title="Blogarden")
        self.set_default_size(940, 560)
        self.set_size_request(720, 460)
        self.set_border_width(14)
        self.set_position(Gtk.WindowPosition.CENTER)

        provider = Gtk.CssProvider()
        provider.load_from_data(APP_CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self.publishing = False
        self.spinner = Gtk.Spinner()

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(outer)

        # header
        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title = Gtk.Label(label="Blogarden")
        title.get_style_context().add_class("title")
        title.set_xalign(0)
        subtitle = Gtk.Label(label=f"{REPO}  ·  ~/garden")
        subtitle.get_style_context().add_class("subtitle")
        subtitle.set_xalign(0)
        header.pack_start(title, False, False, 0)
        header.pack_start(subtitle, False, False, 0)
        outer.pack_start(header, False, False, 0)

        # status card
        self.status_card = Gtk.Frame()
        self.status_card.get_style_context().add_class("card")
        status_grid = Gtk.Grid(column_spacing=16, row_spacing=2)
        self.status_labels: dict[str, Gtk.Label] = {}
        rows = [
            ("branch", "Branch"),
            ("head", "Latest commit"),
            ("pending", "Pending edits"),
            ("last_push", "Last publish"),
            ("autopublish", "Auto-publish"),
            ("heartbeat", "Online pill"),
        ]
        for row, (key, label) in enumerate(rows):
            name = Gtk.Label(label=label.upper())
            name.get_style_context().add_class("key")
            name.set_xalign(0)
            value = Gtk.Label(label="…")
            value.get_style_context().add_class("value")
            value.set_xalign(0)
            value.set_ellipsize(Pango.EllipsizeMode.END)
            status_grid.attach(name, 0, row, 1, 1)
            status_grid.attach(value, 1, row, 1, 1)
            self.status_labels[key] = value
        self.status_card.add(status_grid)
        outer.pack_start(self.status_card, False, False, 0)

        # buttons
        buttons = Gtk.Grid(column_spacing=6, row_spacing=6)
        buttons.set_column_homogeneous(True)
        outer.pack_start(buttons, False, False, 0)

        self.publish_btn = self._button("Publish now", self.on_publish, primary=True)
        buttons.attach(self.publish_btn, 0, 0, 1, 1)
        buttons.attach(self._button("Open notes", lambda *_: open_path(CONTENT_DIR)), 1, 0, 1, 1)
        buttons.attach(self._button("Open Obsidian", lambda *_: self.open_obsidian()), 2, 0, 1, 1)
        buttons.attach(self._button("CSS folder", lambda *_: open_path(CSS_DIR)), 0, 1, 1, 1)
        buttons.attach(self._button("Edit CSS in Zed", lambda *_: self.open_zed(CSS_FILE)), 1, 1, 1, 1)
        buttons.attach(self._button("Open live site", lambda *_: open_url(SITE_URL)), 2, 1, 1, 1)
        buttons.attach(self._button("Preview locally", self.on_preview), 0, 2, 1, 1)
        buttons.attach(self._button("Tools folder", lambda *_: open_path(TOOLS_DIR)), 1, 2, 1, 1)
        buttons.attach(self._button("View push log", self.on_show_log), 2, 2, 1, 1)
        buttons.attach(self._button("Git status", self.on_git_status), 0, 3, 1, 1)
        buttons.attach(self._button("GitHub repo", lambda *_: open_url(GITHUB_URL)), 1, 3, 1, 1)
        buttons.attach(self._button("Refresh status", lambda *_: self.refresh()), 2, 3, 1, 1)

        # footer
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        footer.pack_start(self.spinner, False, False, 0)
        self.footer = Gtk.Label(
            label="Write in Obsidian → press Publish. Nothing publishes automatically."
        )
        self.footer.get_style_context().add_class("dim")
        self.footer.set_xalign(0)
        self.footer.set_line_wrap(True)
        footer.pack_start(self.footer, True, True, 0)
        outer.pack_start(footer, False, False, 0)

        self.refresh()
        self.connect("destroy", Gtk.main_quit)

    def _button(self, label: str, callback, primary: bool = False) -> Gtk.Button:
        button = Gtk.Button(label=label)
        if primary:
            button.get_style_context().add_class("primary")
        button.connect("clicked", callback)
        return button

    # ---- status ---------------------------------------------------------
    def refresh(self) -> None:
        branch = "?"
        head = "?"
        pending = "?"
        try:
            status = run(
                "git",
                "status",
                "--short",
                "--branch",
                "--",
                "content",
                "quartz",
                "quartz.config.yaml",
                "package.json",
                "tools",
            ).stdout.splitlines()
            if status:
                branch = status[0].replace("## ", "").strip()
                changed = [line for line in status[1:] if line.strip()]
                pending = "clean" if not changed else f"{len(changed)} change(s)"
            head = run("git", "log", "-1", "--format=%h  %s").stdout.strip() or "?"
        except Exception as exc:  # pragma: no cover - defensive only
            pending = f"error: {exc}"

        try:
            auto = run("systemctl", "--user", "is-active", "blog-autosync.timer").stdout.strip()
            auto = "on (5 min)" if auto == "active" else "off (manual only)"
        except Exception:
            auto = "unknown"

        try:
            heartbeat = run("systemctl", "--user", "is-active", "blog-heartbeat.timer").stdout.strip()
            heartbeat = "on" if heartbeat == "active" else "off"
        except Exception:
            heartbeat = "unknown"

        if os.path.exists(PUSH_LOG):
            stamp = datetime.fromtimestamp(os.path.getmtime(PUSH_LOG)).strftime("%Y-%m-%d %H:%M")
        else:
            stamp = "never"

        values = {
            "branch": branch,
            "head": head,
            "pending": pending,
            "last_push": stamp,
            "autopublish": auto,
            "heartbeat": heartbeat,
        }
        for key, value in values.items():
            self.status_labels[key].set_text(value)

    # ---- external apps --------------------------------------------------
    def open_obsidian(self) -> None:
        subprocess.Popen(
            ["flatpak", "run", "md.obsidian.Obsidian"],
            cwd=REPO,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    def open_zed(self, path: str) -> None:
        subprocess.Popen(
            ["zed", path],
            cwd=REPO,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    # ---- publish --------------------------------------------------------
    def on_publish(self, *_args) -> None:
        if self.publishing:
            return
        self.publishing = True
        self.publish_btn.set_sensitive(False)
        self.spinner.start()
        self.footer.set_text("Publishing: build → badge guard → deploy → GitHub…")

        def worker() -> None:
            try:
                proc = subprocess.Popen(
                    ["bash", PUSH_SCRIPT],
                    cwd=REPO,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                rc = proc.wait()
            except Exception:
                rc = 1
            GLib.idle_add(self._publish_done, rc)

        threading.Thread(target=worker, daemon=True).start()

    def _publish_done(self, rc: int) -> bool:
        self.publishing = False
        self.publish_btn.set_sensitive(True)
        self.spinner.stop()
        self.refresh()
        if rc == 0:
            self.footer.set_text("Published. Live at blog.nros.me.")
            subprocess.Popen(
                ["notify-send", "Blogarden", "Published to blog.nros.me"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._dialog("Published", "Build, badge guard, deploy, and GitHub push all succeeded.")
        else:
            self.footer.set_text("Publish failed — see the log.")
            subprocess.Popen(
                ["notify-send", "Blogarden", "Publish failed — check the push log"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._text_dialog("Publish failed", tail(PUSH_LOG, 50))
        return False

    # ---- preview --------------------------------------------------------
    def on_preview(self, *_args) -> None:
        cmd = (
            f"cd {shlex.quote(REPO)} && "
            "npx quartz build --serve; "
            "echo; echo 'Preview stopped. Close this window or press Ctrl+C.'; exec bash"
        )
        subprocess.Popen(
            ["kitty", "--title", "Blogarden preview", "-e", "bash", "-lc", cmd],
            cwd=REPO,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    # ---- dialogs --------------------------------------------------------
    def _dialog(self, title: str, text: str) -> None:
        dialog = Gtk.MessageDialog(
            transient_for=self,
            flags=0,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.CLOSE,
            text=title,
        )
        dialog.format_secondary_text(text)
        dialog.run()
        dialog.destroy()

    def _text_dialog(self, title: str, text: str) -> None:
        dialog = Gtk.Dialog(title=title, transient_for=self, flags=0)
        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        dialog.set_default_size(820, 520)
        view = Gtk.TextView()
        view.set_editable(False)
        view.set_monospace(True)
        view.get_buffer().set_text(text)
        scroller = Gtk.ScrolledWindow()
        scroller.add(view)
        dialog.get_content_area().add(scroller)
        dialog.show_all()
        dialog.run()
        dialog.destroy()

    def on_show_log(self, *_args) -> None:
        self._text_dialog("Blogarden push log", tail(PUSH_LOG, 120))

    def on_git_status(self, *_args) -> None:
        status = run("git", "status", "--short", "--branch").stdout.strip()
        head = run("git", "log", "-3", "--format=%h  %ad  %s", "--date=short").stdout.strip()
        self._text_dialog("Git status", f"{status}\n\nRecent commits:\n{head}")


def main() -> int:
    app = Blogarden()
    if "--check" in sys.argv:
        app.show_all()
        GLib.idle_add(Gtk.main_quit)
        Gtk.main()
        print("Blogarden GUI check OK")
        return 0
    app.show_all()
    Gtk.main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
