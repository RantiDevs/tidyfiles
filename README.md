# tidyfiles

A small command-line tool that sorts a messy folder into subfolders by file type. Python standard library only.

## Safe by design

- **Preview first:** nothing moves unless you pass `--apply`.
- **Undo:** every move is logged as it happens, so even a half-finished run can be reversed.
- **No overwrites:** name clashes become `name (1).ext`.
- **No deleting:** the duplicate finder only reports.

## Usage

```bash
python tidyfiles.py sort ~/Downloads            # preview
python tidyfiles.py sort ~/Downloads --apply    # move
python tidyfiles.py undo ~/Downloads            # put everything back
python tidyfiles.py duplicates ~/Downloads      # list identical files
```

Needs Python 3.10 or newer.

## Tests

```bash
python -m unittest discover -s tests -t .
```

## Design notes

- Duplicates are compared by size first, and only same-sized files are hashed.
- A second sort is refused while an undo log exists, so the log is never overwritten.
- Only files directly in the folder are sorted. Hidden files and links are left alone.
