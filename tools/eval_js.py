#!/usr/bin/env python3
"""Load a page in WebKitGTK and print the result of a JavaScript expression.

    python3 tools/eval_js.py --url http://127.0.0.1:8123/writing/ \
        --js "document.querySelectorAll('[data-tags]:not([hidden])').length"

Used as a smoke test for the interactive bits (tag filter, progress bar).
"""

import argparse
import json
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")

from gi.repository import GLib, Gtk, WebKit2  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--js", required=True)
    ap.add_argument("--wait", type=int, default=1200)
    args = ap.parse_args()

    win = Gtk.OffscreenWindow()
    win.set_default_size(1440, 900)
    web = WebKit2.WebView()
    win.add(web)
    win.show_all()

    state = {"ok": False, "value": None}

    def run_js():
        web.run_javascript(args.js, None, on_done, None)
        return False

    def on_done(wv, res, _data=None):
        try:
            value = wv.run_javascript_finish(res)
            state["value"] = value.get_js_value().to_string() if value else None
            state["ok"] = True
        except Exception as exc:  # noqa: BLE001
            print("js failed:", repr(exc), file=sys.stderr)
        Gtk.main_quit()

    def on_load(wv, event):
        if event == WebKit2.LoadEvent.FINISHED:
            GLib.timeout_add(args.wait, run_js)

    web.connect("load-changed", on_load)
    web.load_uri(args.url)
    GLib.timeout_add(20000, lambda: (Gtk.main_quit(), False)[1])
    Gtk.main()

    if not state["ok"]:
        return 1
    print(json.dumps(state["value"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
