#!/usr/bin/env python3
"""dupfinder: find duplicate files in a folder by content.

Read-only: it never deletes, moves or modifies anything.
Files are grouped by size first, then by SHA-256 hash, so only files that
could really be identical are read in full.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import sys
from collections import defaultdict

CHUNK = 1024 * 1024


def human_size(n):
    """Format a byte count, e.g. 1536 -> '1.5 KB'."""
    size = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024


def hash_file(path):
    """SHA-256 of a file, read in chunks."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _matches(name, patterns):
    return any(fnmatch.fnmatch(name, pattern) for pattern in patterns)


def _normalize_extensions(extensions):
    """['JPG', '.png'] -> {'.jpg', '.png'}; None or empty means every file."""
    if not extensions:
        return None
    return {"." + e.lower().lstrip(".") for e in extensions}


def find_duplicates(root, min_size=1, exclude=(), extensions=None):
    """Return a list of groups. Each group is a dict with the file size and the
    paths of identical files. Sorted by wasted space, biggest first.

    exclude: glob patterns matched against file and folder names (e.g. ".git",
    "node_modules", "*.tmp"); matching folders are not entered at all.
    extensions: only consider files with these extensions (case-insensitive).
    Symlinks are skipped, and files that cannot be read are ignored.
    """
    allowed = _normalize_extensions(extensions)
    by_size = defaultdict(list)
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not _matches(d, exclude)]
        for name in files:
            if _matches(name, exclude):
                continue
            if allowed and os.path.splitext(name)[1].lower() not in allowed:
                continue
            path = os.path.join(folder, name)
            if os.path.islink(path):
                continue
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            if size >= min_size:
                by_size[size].append(path)

    groups = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_hash = defaultdict(list)
        for path in paths:
            try:
                by_hash[hash_file(path)].append(path)
            except OSError:
                continue
        for same in by_hash.values():
            if len(same) > 1:
                groups.append({"size": size, "paths": sorted(same)})

    groups.sort(key=lambda g: (-wasted_bytes(g), g["paths"][0]))
    return groups


def wasted_bytes(group):
    """Space that could be freed by keeping only one copy."""
    return group["size"] * (len(group["paths"]) - 1)


def format_report(groups):
    if not groups:
        return "No duplicates found."
    lines = []
    for i, group in enumerate(groups, 1):
        copies = len(group["paths"])
        lines.append(
            f"Group {i}: {copies} copies x {human_size(group['size'])} "
            f"(wasted {human_size(wasted_bytes(group))})"
        )
        lines.extend(f"  {path}" for path in group["paths"])
        lines.append("")
    total = sum(wasted_bytes(g) for g in groups)
    lines.append(f"{len(groups)} duplicate group(s), {human_size(total)} could be freed.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find duplicate files by content (read-only)")
    parser.add_argument("path", help="folder to scan")
    parser.add_argument("--min-size", type=int, default=1,
                        help="ignore files smaller than this many bytes (default 1, skips empty files)")
    parser.add_argument("--exclude", action="append", default=[], metavar="PATTERN",
                        help="skip files and folders matching this glob, repeatable (e.g. --exclude .git)")
    parser.add_argument("--ext", action="append", default=[], metavar="EXT",
                        help="only check files with this extension, repeatable (e.g. --ext jpg --ext png)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)

    if not os.path.isdir(args.path):
        parser.error(f"not a folder: {args.path}")
    groups = find_duplicates(args.path, args.min_size, args.exclude, args.ext)
    if args.json:
        print(json.dumps(groups, indent=2))
    else:
        print(format_report(groups))


if __name__ == "__main__":
    main(sys.argv[1:])
