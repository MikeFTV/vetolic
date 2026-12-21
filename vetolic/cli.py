"""Command line interface."""

import argparse
import json
import os
import shutil
import sys
import textwrap

from . import __version__
from . import rules as R
from .scanner import scan

COLORS = {"high": "1;31", "medium": "1;33", "low": "36"}


def _paint(text, code, on):
    return "\x1b[%sm%s\x1b[0m" % (code, text) if on else text


def render(path, scanned, findings, color, width):
    """Return the human-readable report as a string."""
    lines = []
    pkgs = {(f.package, f.version) for f in findings}
    if findings:
        findings = sorted(findings, key=lambda f: (-R.RANK[f.severity], f.package, f.file, f.line))
        lines.append(_paint("%-8s %-24s %s" % ("SEVERITY", "PACKAGE", "RULE"),
                            "1", color))
        for f in findings:
            name = f.package + ("@" + f.version if f.version else "")
            sev = _paint("%-8s" % f.severity.upper(), COLORS[f.severity], color)
            lines.append("%s %-24s %s" % (sev, name, f.rule))
            for part in textwrap.wrap("at %s:%d" % (f.file, f.line), max(width - 9, 40),
                                      break_long_words=True):
                lines.append(_paint("         " + part, "2", color))
            for part in textwrap.wrap(f.excerpt, max(width - 12, 40)):
                lines.append(_paint("         > " + part, "2", color))
        lines.append("")
    counts = {s: sum(1 for f in findings if f.severity == s) for s in R.SEVERITIES}
    summary = "Scanned %d package%s, flagged %d (%d high, %d medium, %d low finding%s)." % (
        scanned, "" if scanned == 1 else "s", len(pkgs),
        counts["high"], counts["medium"], counts["low"],
        "" if len(findings) == 1 else "s")
    lines.append(_paint(summary, "1", color))
    if not findings:
        lines.append("Nothing to flag under %s." % path)
    return "\n".join(lines)


def build_parser():
    p = argparse.ArgumentParser(
        prog="vetolic",
        description="Find dependency licenses that ban AI companies or AI training.")
    p.add_argument("path", nargs="?", default=".", help="project to scan (default: .)")
    p.add_argument("--json", action="store_true", help="print JSON instead of a table")
    p.add_argument("--min-severity", choices=R.SEVERITIES, default="low",
                   help="hide findings below this level (default: low)")
    p.add_argument("--ignore", action="append", default=[], metavar="PKG",
                   help="skip a package by name, wildcards allowed; repeatable")
    p.add_argument("--fail-on", choices=("high", "medium", "low", "never"), default="high",
                   help="exit 1 if a shown finding reaches this level (default: high)")
    p.add_argument("--color", choices=("auto", "always", "never"), default="auto",
                   help="colors in the table (default: auto)")
    p.add_argument("--version", action="version", version="vetolic " + __version__)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if not os.path.isdir(args.path):
        print("vetolic: not a directory: %s" % args.path, file=sys.stderr)
        return 2
    scanned, findings = scan(args.path, args.ignore)
    floor = R.RANK[args.min_severity]
    findings = [f for f in findings if R.RANK[f.severity] >= floor]

    if args.json:
        doc = {"path": args.path, "scanned": scanned,
               "flagged": len({(f.package, f.version) for f in findings}),
               "findings": [f._asdict() for f in findings]}
        print(json.dumps(doc, indent=2))
    else:
        color = args.color == "always" or (
            args.color == "auto" and sys.stdout.isatty() and not os.environ.get("NO_COLOR"))
        width = shutil.get_terminal_size((100, 24)).columns
        print(render(args.path, scanned, findings, color, width))

    if args.fail_on != "never":
        limit = R.RANK[args.fail_on]
        if any(R.RANK[f.severity] >= limit for f in findings):
            return 1
    return 0
