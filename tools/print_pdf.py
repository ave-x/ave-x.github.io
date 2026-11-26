#!/usr/bin/env python3
"""Render an HTML file to PDF with WebKitGTK (no LibreOffice required).

    python3 tools/print_pdf.py --url file:///abs/page.html --out build/page.pdf

Pagination and margins come from CSS @page; this only drives the export.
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
    ap.add_argument("--wait", type=int, default=2500)
    args = ap.parse_args()

    win = Gtk.OffscreenWindow()
    win.set_default_size(1000, 1400)
    web = WebKit2.WebView()
    win.add(web)
    win.show_all()

    state = {"ok": False}

    def export() -> bool:
        op = WebKit2.PrintOperation.new(web)
        op.set_export_filename(args.out)

        settings = Gtk.PrintSettings()
        settings.set(Gtk.PRINT_SETTINGS_OUTPUT_FILE_FORMAT, "pdf")
        op.set_print_settings(settings)

        page = Gtk.PageSetup()
        page.set_paper_size(Gtk.PaperSize.new_custom("cv", "CV", 595, 842, Gtk.Unit.POINTS))
        for setter in (
            page.set_top_margin,
            page.set_bottom_margin,
            page.set_left_margin,
            page.set_right_margin,
        ):
            setter(0, Gtk.Unit.POINTS)
        op.set_page_setup(page)

        def finished(_op, _res) -> None:
            state["ok"] = True
            Gtk.main_quit()

        def failed(_op, err) -> None:
            print(f"print failed: {err}", file=sys.stderr)
            Gtk.main_quit()

        op.connect("finished", finished)
        op.connect("failed", failed)
        op.run(Gtk.PrintOperationAction.EXPORT_TO_PDF, None)
        return False

    def on_load(wv, event):
        if event == WebKit2.LoadEvent.FINISHED:
            GLib.timeout_add(args.wait, export)

    web.connect("load-changed", on_load)
    web.load_uri(args.url)

    def timeout() -> bool:
        print("timed out", file=sys.stderr)
        Gtk.main_quit()
        return False

    GLib.timeout_add(30000, timeout)
    Gtk.main()
    return 0 if state["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
