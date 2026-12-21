"""Walk a project and collect findings. Reads files only, never the network."""

import fnmatch
import json
import os
import codecs
import re
from collections import namedtuple

from . import rules as R

MAX_BYTES = 256 * 1024  # bytes read per file
SKIP_DIRS = {".git", "__pycache__", ".hg", ".svn"}
LICENSE_NAME = re.compile(r"^(licen[sc]e|copying|notice)", re.IGNORECASE)
MITNC = next(r for r in R.RULES if r.id == "LICENSEREF-MITNC")

Finding = namedtuple("Finding", "package version file line excerpt rule severity")
Package = namedtuple("Package", "name version files declared")


def _read(path):
    try:
        with open(path, "rb") as fh:
            data = fh.read(MAX_BYTES)
    except OSError:
        return None
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16", "replace")
    return data.decode("utf-8", "replace")


def _line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def _excerpt(text, start, end):
    ls = text.rfind("\n", 0, start) + 1
    le = text.find("\n", end)
    le = len(text) if le < 0 else le
    line = re.sub(r"\s+", " ", text[ls:le].strip())
    if len(line) > 180:
        a = max(0, start - ls - 70)
        line = ("..." if a else "") + line[a : a + 170].strip() + "..."
    return line


def scan_text(text, rel, pkg, version):
    """Apply the regex rules to one text. One finding per rule."""
    hits = {}
    for rule in R.RULES:
        for pat in rule.patterns:
            m = pat.search(text)
            if m and (rule.id not in hits or m.start() < hits[rule.id][0]):
                hits[rule.id] = (m.start(), m.end(), rule)
    out = []
    for start, end, rule in hits.values():
        if any(s in hits for s in rule.supersedes):
            continue
        out.append(Finding(pkg, version, rel, _line_of(text, start),
                           _excerpt(text, start, end), rule.id, rule.severity))
    return out


def scan_declared(value, rel, line, pkg, version):
    """Check one declared license identifier or expression."""
    out = [Finding(pkg, version, rel, line, value, MITNC.id, MITNC.severity)
           for pat in MITNC.patterns if pat.search(value)]
    out += [Finding(pkg, version, rel, line, ident, R.SPDX_UNKNOWN.id,
                    R.SPDX_UNKNOWN.severity)
            for ident in R.unknown_spdx_ids(value)]
    return out


def _license_files(directory):
    try:
        names = sorted(os.listdir(directory))
    except OSError:
        return []
    return [os.path.join(directory, n) for n in names
            if LICENSE_NAME.match(n) and os.path.isfile(os.path.join(directory, n))]


def _npm_package(d, fallback):
    manifest = os.path.join(d, "package.json")
    text = _read(manifest)
    name, version, declared = fallback, None, []
    if text is not None:
        try:
            data = json.loads(text)
        except ValueError:
            data = {}
        if isinstance(data, dict):
            name = data.get("name") or fallback
            version = data.get("version")
            lic = data.get("license", data.get("licenses"))
            for v in (lic if isinstance(lic, list) else [lic]):
                if isinstance(v, dict):
                    v = v.get("type")
                if isinstance(v, str) and v:
                    declared.append(v)
    files = [manifest] if text is not None else []
    return Package(name, version, files + _license_files(d), declared)


def _dist_info(d):
    meta = os.path.join(d, "METADATA")
    if not os.path.isfile(meta):
        return None
    name, _, version = os.path.basename(d)[: -len(".dist-info")].partition("-")
    head = (_read(meta) or "").split("\n\n", 1)[0]
    for key in ("Name", "Version"):
        m = re.search(r"^%s:[ \t]*(.+)$" % key, head, re.M)
        if m and key == "Name":
            name = m.group(1).strip()
        elif m:
            version = m.group(1).strip()
    declared = [m.group(1).strip() for m in
                re.finditer(r"^(?:License-Expression|License):[ \t]*(.+)$", head, re.M)]
    files = [meta] + _license_files(d)
    for base, dirs, _ in os.walk(os.path.join(d, "licenses")):
        dirs.sort()
        files += _license_files(base)
    return Package(name, version or None, files, declared)


def _is_npm_package_dir(parts):
    """True for node_modules/<pkg> and node_modules/@scope/<pkg>, not deeper."""
    if "node_modules" not in parts:
        return False
    i = len(parts) - 1 - parts[::-1].index("node_modules")
    tail = parts[i + 1:]
    return len(tail) == 1 or (len(tail) == 2 and tail[0].startswith("@"))


def _metadata_header(text):
    """Keep only the License* fields of a METADATA header (line numbers kept)."""
    head = text.split("\n\n", 1)[0]
    keep, out = False, []
    for line in head.split("\n"):
        if line[:1] not in ("", " ", "\t"):
            keep = line.startswith("License")
        out.append(line if keep else "")
    return "\n".join(out)


def _ignored(name, patterns):
    low = name.lower()
    return any(fnmatch.fnmatch(low, p.lower()) for p in patterns)


def iter_packages(root):
    """Yield the project itself and every installed dependency found."""
    for base, dirs, _ in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        parts = os.path.relpath(base, root).split(os.sep)
        rel_name = "/".join(parts)
        if base == root:
            pkg = _npm_package(base, os.path.basename(root) + " (project)")
            if pkg.files:
                yield pkg
        elif base.endswith(".dist-info"):
            pkg = _dist_info(base)
            if pkg:
                yield pkg
            dirs[:] = []
        elif _is_npm_package_dir(parts) and os.path.isfile(
                os.path.join(base, "package.json")):
            yield _npm_package(base, rel_name.split("node_modules/")[-1])
        elif "vendor" in parts[:-1] and "node_modules" not in parts \
                and _license_files(base):
            yield Package("vendor/" + rel_name.split("vendor/", 1)[-1], None,
                          _license_files(base), [])


def scan(root, ignore=()):
    """Return (scanned_count, findings)."""
    root = os.path.abspath(root)
    scanned, findings = 0, []
    for pkg in iter_packages(root):
        if _ignored(pkg.name, ignore):
            continue
        scanned += 1
        seen = set()

        def add(items):
            for f in items:
                key = (f.file, f.rule, f.excerpt if f.rule == "SPDX-UNKNOWN" else "")
                if key not in seen:
                    seen.add(key)
                    findings.append(f)

        manifest = None
        for path in pkg.files:
            text = _read(path)
            if text is None:
                continue
            rel = os.path.relpath(path, root)
            if path.endswith(("METADATA", "package.json")):
                manifest = (rel, text)
                # Manifests: only the header and the declared license count.
                text = "" if path.endswith("package.json") else _metadata_header(text)
            add(scan_text(text, rel, pkg.name, pkg.version))
            for m in re.finditer(r"SPDX-License-Identifier:[ \t]*([^\n*]+)", text):
                add(scan_declared(m.group(1).strip(), rel,
                                  _line_of(text, m.start()), pkg.name, pkg.version))
        for value in pkg.declared:
            rel, text = manifest if manifest else ("?", "")
            idx = text.find(value)
            add(scan_declared(value, rel, _line_of(text, idx) if idx >= 0 else 1,
                              pkg.name, pkg.version))
    return scanned, findings
