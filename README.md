# dupfinder

A small command-line tool that finds duplicate files in a folder by content
and tells you how much space they waste.

It is **read-only**: it never deletes, moves or changes anything. No
dependencies, just Python 3.8+.

## Usage

```bash
python dupfinder.py ~/Downloads
python dupfinder.py ~/Downloads --min-size 1048576   # ignore files under 1 MB
python dupfinder.py ~/Downloads --json               # machine-readable output
python dupfinder.py ~/code --exclude .git --exclude node_modules
python dupfinder.py ~/Pictures --ext jpg --ext png   # only compare photos
```

Example output:

```
Group 1: 3 copies x 2.9 MB (wasted 5.7 MB)
  demo/backup/trip-copy.jpg
  demo/backup/trip.jpg
  demo/photos/trip.jpg

Group 2: 2 copies x 13 B (wasted 13 B)
  demo/backup/notes.txt
  demo/notes.txt

2 duplicate group(s), 5.7 MB could be freed.
```

| Option | Meaning | Default |
|---|---|---|
| `path` | Folder to scan (subfolders included) | required |
| `--min-size` | Ignore files smaller than this many bytes | 1 (skips empty files) |
| `--exclude PATTERN` | Skip files and folders whose name matches a glob (repeatable). Matching folders are not entered | none |
| `--ext EXT` | Only check files with this extension, case-insensitive, dot optional (repeatable) | all files |
| `--json` | Print the result as JSON | off |

## How it works

1. Walk the folder and group files by size. A file with a unique size cannot
   be a duplicate, so it is never read.
2. For each size shared by two or more files, compute a SHA-256 hash in chunks
   (large files are not loaded into memory).
3. Files with the same size and hash are reported as one group, biggest wasted
   space first.

Symlinks are skipped and unreadable files are ignored.

## Tests

```bash
pip install pytest
pytest
```
