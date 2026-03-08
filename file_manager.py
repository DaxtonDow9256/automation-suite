"""
file_manager.py
===============
A utility for organizing and bulk-renaming files in a directory.

Features:
    - Organize files into subfolders by extension
    - Bulk rename files with a prefix, suffix, or sequential numbering
    - Undo-safe: generates a rename log so changes can be reversed
    - Dry-run mode: preview changes before applying them

Author: Daxton Dow
GitHub: https://github.com/DaxtonDow9256
"""

import os
import shutil
import json
import argparse
from pathlib import Path
from datetime import datetime


# ---------------------------------------------------------------------------
# Extension → Folder mapping
# ---------------------------------------------------------------------------
EXTENSION_MAP = {
    "Images":     [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp"],
    "Videos":     [".mp4", ".mov", ".avi", ".mkv", ".wmv"],
    "Documents":  [".pdf", ".docx", ".doc", ".txt", ".md", ".xlsx", ".csv"],
    "Audio":      [".mp3", ".wav", ".flac", ".aac", ".ogg"],
    "Archives":   [".zip", ".tar", ".gz", ".rar", ".7z"],
    "Code":       [".py", ".js", ".html", ".css", ".ts", ".json", ".sh"],
    "Other":      [],   # catch-all
}


def get_category(extension: str) -> str:
    """
    Return the folder category for a given file extension.

    Args:
        extension: File extension including the dot, e.g. '.jpg'.

    Returns:
        Category name as a string (e.g. 'Images', 'Other').
    """
    ext = extension.lower()
    for category, extensions in EXTENSION_MAP.items():
        if ext in extensions:
            return category
    return "Other"


def organize_directory(directory: str, dry_run: bool = False) -> dict:
    """
    Move files in a directory into subfolders based on file type.

    Args:
        directory: Path to the directory to organize.
        dry_run:   If True, print planned moves without executing them.

    Returns:
        A dict mapping original file paths to destination paths.
    """
    base = Path(directory)
    if not base.is_dir():
        raise NotADirectoryError(f"'{directory}' is not a valid directory.")

    move_log = {}

    for item in base.iterdir():
        if item.is_dir():
            continue  # skip subdirectories

        category = get_category(item.suffix)
        dest_folder = base / category
        dest_path = dest_folder / item.name

        move_log[str(item)] = str(dest_path)

        if dry_run:
            print(f"[DRY RUN] Would move: {item.name}  →  {category}/")
        else:
            dest_folder.mkdir(exist_ok=True)
            shutil.move(str(item), str(dest_path))
            print(f"Moved: {item.name}  →  {category}/")

    if not dry_run:
        _save_log(directory, "organize", move_log)

    return move_log


def bulk_rename(
    directory: str,
    prefix: str = "",
    suffix: str = "",
    sequential: bool = False,
    start: int = 1,
    dry_run: bool = False,
) -> dict:
    """
    Bulk-rename all files in a directory.

    Rename options (combinable):
        - Add a prefix to every filename.
        - Add a suffix before the extension.
        - Replace the base filename with a sequential number.

    Args:
        directory:  Path to the directory containing files to rename.
        prefix:     String to prepend to each filename.
        suffix:     String to append before the file extension.
        sequential: If True, replace filenames with sequential numbers.
        start:      Starting number for sequential mode (default 1).
        dry_run:    If True, preview renames without applying them.

    Returns:
        A dict mapping old filenames to new filenames.

    Example:
        bulk_rename('/photos', prefix='vacation_', sequential=True)
        # IMG_001.jpg → vacation_1.jpg
        # IMG_002.jpg → vacation_2.jpg
    """
    base = Path(directory)
    if not base.is_dir():
        raise NotADirectoryError(f"'{directory}' is not a valid directory.")

    files = sorted([f for f in base.iterdir() if f.is_file()])
    rename_log = {}

    for idx, file in enumerate(files, start=start):
        stem = str(idx) if sequential else file.stem
        new_name = f"{prefix}{stem}{suffix}{file.suffix}"
        new_path = base / new_name

        rename_log[file.name] = new_name

        if dry_run:
            print(f"[DRY RUN] {file.name}  →  {new_name}")
        else:
            file.rename(new_path)
            print(f"Renamed: {file.name}  →  {new_name}")

    if not dry_run:
        _save_log(directory, "rename", rename_log)

    return rename_log


def undo_last_rename(directory: str) -> None:
    """
    Reverse the most recent bulk_rename operation using the saved log.

    Args:
        directory: The directory where the rename was performed.
    """
    log_path = Path(directory) / ".rename_log.json"
    if not log_path.exists():
        print("No rename log found. Nothing to undo.")
        return

    with open(log_path) as f:
        log = json.load(f)

    rename_log = log.get("rename", {})
    base = Path(directory)

    for old_name, new_name in rename_log.items():
        new_path = base / new_name
        old_path = base / old_name
        if new_path.exists():
            new_path.rename(old_path)
            print(f"Reverted: {new_name}  →  {old_name}")
        else:
            print(f"Warning: '{new_name}' not found, skipping.")


def _save_log(directory: str, operation: str, log: dict) -> None:
    """
    Save an operation log to a hidden JSON file for undo support.

    Args:
        directory: Target directory path.
        operation: Operation name ('rename' or 'organize').
        log:       Dict of old→new path mappings.
    """
    log_path = Path(directory) / ".rename_log.json"
    data = {}
    if log_path.exists():
        with open(log_path) as f:
            data = json.load(f)

    data[operation] = log
    data["timestamp"] = datetime.now().isoformat()

    with open(log_path, "w") as f:
        json.dump(data, f, indent=2)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="File Manager — organize and bulk-rename files."
    )
    parser.add_argument("directory", help="Target directory path")
    parser.add_argument("--organize", action="store_true", help="Organize files by type")
    parser.add_argument("--rename", action="store_true", help="Bulk rename files")
    parser.add_argument("--prefix", default="", help="Prefix for renamed files")
    parser.add_argument("--suffix", default="", help="Suffix for renamed files")
    parser.add_argument("--sequential", action="store_true", help="Use sequential numbering")
    parser.add_argument("--start", type=int, default=1, help="Starting number (default: 1)")
    parser.add_argument("--undo", action="store_true", help="Undo last rename")
    parser.add_argument("--dry-run", action="store_true", help="Preview without making changes")

    args = parser.parse_args()

    if args.undo:
        undo_last_rename(args.directory)
    elif args.organize:
        organize_directory(args.directory, dry_run=args.dry_run)
    elif args.rename:
        bulk_rename(
            args.directory,
            prefix=args.prefix,
            suffix=args.suffix,
            sequential=args.sequential,
            start=args.start,
            dry_run=args.dry_run,
        )
    else:
        parser.print_help()
