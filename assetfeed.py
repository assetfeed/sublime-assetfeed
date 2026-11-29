import os
import threading

import sublime
import sublime_plugin

from . import assetfeed_core as core

SETTINGS = "AssetFeed.sublime-settings"
PANEL = "assetfeed"


def _api_key():
    key = sublime.load_settings(SETTINGS).get("api_key") or os.environ.get("ASSETFEED_API_KEY") or ""
    return key.strip()


class AssetfeedCheckCommand(sublime_plugin.TextCommand):
    """AssetFeed: Check AI Text. Checks the first selection, or the whole file when nothing is selected."""

    def run(self, edit):
        view = self.view
        region = next((r for r in view.sel() if not r.empty()), sublime.Region(0, view.size()))
        paras = core.paragraphs(view.substr(region), view.rowcol(region.begin())[0])
        window = view.window()
        if not paras:
            return sublime.status_message("AssetFeed: " + core.NOTHING)
        key = _api_key()
        if not key:
            return sublime.error_message("AssetFeed: " + core.NO_KEY)
        timeout = sublime.load_settings(SETTINGS).get("timeout") or 60
        sublime.status_message("AssetFeed: " + core.CHECKING)

        def work():
            result, error = core.check(key, paras, timeout)
            lines = core.summary(result, paras) if result else [error]
            sublime.set_timeout(lambda: show(window, lines), 0)

        threading.Thread(target=work, daemon=True).start()


def show(window, lines):
    if window is None:
        return
    panel = window.create_output_panel(PANEL)
    panel.set_read_only(False)
    panel.run_command("append", {"characters": "\n".join(lines) + "\n"})
    panel.set_read_only(True)
    window.run_command("show_panel", {"panel": "output." + PANEL})
