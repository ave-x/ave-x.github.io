#!/usr/bin/env python3
"""Screenshot a local page with WebKitGTK, offscreen.

    python3 tools/shot.py --url http://127.0.0.1:8123/ --out shots/home.png \
        --width 1440 --height 960 --full

Used only for design review and for baking the social card. Nothing here
touches the published site.
"""

import argparse
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")

from gi.repository import GLib, Gtk, WebKit2  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=1440)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--wait", type=int, default=1400, help="ms after load")
    ap.add_argument("--timeout", type=int, default=30000)
    ap.add_argument("--js", default="")
    ap.add_argument("--scale", type=float, default=1.0)
    args = ap.parse_args()

    win = Gtk.OffscreenWindow()
    win.set_default_size(args.width, args.height)
    web = WebKit2.WebView()
    web.set_size_request(args.width, args.height)
    win.add(web)
    win.show_all()

    if args.scale and args.scale != 1.0:
        web.set_zoom_level(args.scale)

    state = {"ok": False}

    def do_shot():
        region = (
            WebKit2.SnapshotRegion.FULL_DOCUMENT
            if args.full
            else WebKit2.SnapshotRegion.VISIBLE
        )
        web.get_snapshot(region, WebKit2.SnapshotOptions.NONE, None, on_snapshot)
        return False

    def on_snapshot(wv, res, _data=None):
        try:
            surface = wv.get_snapshot_finish(res)
            surface.write_to_png(args.out)
            state["ok"] = True
        except Exception as exc:  # noqa: BLE001
            print("snapshot failed:", repr(exc), file=sys.stderr)
        Gtk.main_quit()

    def on_load(wv, event):
        if event != WebKit2.LoadEvent.FINISHED:
            return
        if args.js:
            wv.run_javascript(args.js, None, None, None)
        GLib.timeout_add(args.wait, do_shot)

    web.connect("load-changed", on_load)
    web.load_uri(args.url)

    def on_timeout():
        print("timed out", file=sys.stderr)
        Gtk.main_quit()
        return False

    GLib.timeout_add(args.timeout, on_timeout)
    Gtk.main()
    return 0 if state["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
