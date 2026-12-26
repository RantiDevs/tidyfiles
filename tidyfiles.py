"""tidyfiles: sort a folder into subfolders by file type, with preview and undo.

Standard library only. Nothing moves unless you pass --apply, nothing is ever
deleted, and no existing file is overwritten.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

LOG_NAME = ".tidyfiles-log.json"
CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".heic"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".xlsx", ".csv", ".pptx"},
    "Video": {".mp4", ".mkv", ".mov", ".avi", ".webm"},
    "Audio": {".mp3", ".wav", ".m4a", ".flac", ".ogg"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
}


def category(path):
    suffix = path.suffix.lower()
    return next((name for name, exts in CATEGORIES.items() if suffix in exts), "Other")


def files_in(folder):
    """Visible regular files directly inside folder (links are left alone)."""
    return sorted(
        p for p in folder.iterdir()
        if p.is_file() and not p.is_symlink() and not p.name.startswith(".")
    )


def free_name(target, taken):
    """Return target, or 'name (1).ext' and so on if it is already used."""
    candidate, n = target, 1
    while candidate.exists() or candidate in taken:
        candidate = target.with_name(f"{target.stem} ({n}){target.suffix}")
        n += 1
    return candidate


def plan(folder):
    moves, taken = [], set()
    for source in files_in(folder):
        target = free_name(folder / category(source) / source.name, taken)
        taken.add(target)
        moves.append((source, target))
    return moves


def apply_moves(folder, moves):
    """Move files, saving the log after each one so a failed run can be undone."""
    log_path = folder / LOG_NAME
    if log_path.exists():
        raise RuntimeError("An earlier run has not been undone. Run 'undo' or delete the log file.")
    done = []
    for source, target in moves:
        target.parent.mkdir(exist_ok=True)
        if target.exists():
            raise RuntimeError(f"{target} appeared during the run; stopping")
        source.rename(target)
        done.append([source.relative_to(folder).as_posix(), target.relative_to(folder).as_posix()])
        log_path.write_text(json.dumps(done), encoding="utf-8")
    return len(done)


def undo(folder):
    """Put files back. Entries that cannot be restored stay in the log."""
    log_path = folder / LOG_NAME
    if not log_path.exists():
        return 0, []
    restored, left = 0, []
    for original, moved in reversed(json.loads(log_path.read_text(encoding="utf-8"))):
        source, target = folder / moved, folder / original
        if source.is_file() and not target.exists():
            source.rename(target)
            restored += 1
            if not any(source.parent.iterdir()):
                source.parent.rmdir()
        else:
            left.append([original, moved])
    if left:
        log_path.write_text(json.dumps(left[::-1]), encoding="utf-8")
    else:
        log_path.unlink()
    return restored, left


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def duplicates(folder):
    """Groups of files with identical content, including subfolders."""
    by_size = {}
    for p in folder.rglob("*"):
        if p.is_file() and not p.is_symlink() and p.name != LOG_NAME:
            by_size.setdefault(p.stat().st_size, []).append(p)
    by_hash = {}
    for group in by_size.values():
        if len(group) > 1:  # only hash files that share a size
            for p in group:
                by_hash.setdefault(digest(p), []).append(p)
    return sorted(sorted(g) for g in by_hash.values() if len(g) > 1)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tidyfiles", description="Sort files by type, safely.")
    parser.add_argument("command", choices=["sort", "undo", "duplicates"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--apply", action="store_true", help="actually move files (sort only)")
    args = parser.parse_args(argv)
    folder = args.folder
    if not folder.is_dir():
        parser.error(f"not a folder: {folder}")
    try:
        if args.command == "sort":
            moves = plan(folder)
            for source, target in moves:
                print(f"{source.name} -> {target.relative_to(folder).as_posix()}")
            if args.apply and moves:
                print(f"Moved {apply_moves(folder, moves)} file(s).")
            else:
                print(f"{len(moves)} file(s) to move. Add --apply to move them.")
        elif args.command == "undo":
            restored, left = undo(folder)
            print(f"Restored {restored} file(s), {len(left)} could not be restored.")
        else:
            groups = duplicates(folder)
            for group in groups:
                print("Same content:", *(f"  {p.relative_to(folder).as_posix()}" for p in group), sep="\n")
            print(f"{len(groups)} duplicate group(s). Nothing was deleted.")
    except (OSError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
