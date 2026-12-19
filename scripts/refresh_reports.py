#!/usr/bin/env python3
"""
Re-render every YAML-backed report against the current spreadsheet.

The club picks an artist first and the albums over the following days, so a
report is routinely written before its highlights exist. Re-rendering only the
current artist left older reports stranded -- blues_traveler and dolly_parton
both sat with no stars at all, because by the time their albums were chosen the
club had moved on.

Rendering is idempotent, so this is safe to run every time: reports that are
already correct produce identical bytes and nothing is committed. It also
carries a stylesheet or template change into every report at once.

One broken report does not hide the others: everything is rendered, and the
failures are reported together at the end.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import club
import render_report

REPO = SCRIPTS.parent
REPORT_YAML = REPO / "data" / "reports"


def sheet_highlights(sheet_id: str | None, path: str | None) -> dict[str, str]:
    """slug -> the albums the club chose for that artist, as render_report wants."""
    wb = club.load_workbook(sheet_id, path)
    ws = club.sessions_tab(wb)
    header_row, header = club.find_header(ws)
    members = club.find_members(header)
    aliases = club.load_aliases()
    sessions = club.read_sessions(ws, header, header_row, members, aliases)
    return {s["slug"]: "; ".join(s["albums"]) for s in sessions}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheet-id")
    ap.add_argument("--file", help="read a local .xlsx instead of downloading")
    args = ap.parse_args(argv)

    import os
    sheet_id = args.sheet_id or os.environ.get("CLUB_SHEET_ID")
    try:
        highlights = sheet_highlights(sheet_id, args.file)
    except club.SheetError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    reports = sorted(REPORT_YAML.glob("*.yaml"))
    if not reports:
        print("No YAML reports to refresh.")
        return 0

    failed: list[str] = []
    no_albums: list[str] = []
    for src in reports:
        slug = src.stem
        albums = highlights.get(slug, "")
        if slug not in highlights:
            # A report whose artist is no longer in the sheet still deserves
            # re-rendering, just without highlights.
            no_albums.append(slug)
        code = render_report.main([str(src), "--highlight", albums])
        if code != 0:
            failed.append(slug)

    print(f"\nRefreshed {len(reports) - len(failed)} of {len(reports)} reports.")
    if no_albums:
        print(f"  no sheet row found for: {', '.join(no_albums)}")
    if failed:
        print(f"  FAILED: {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
