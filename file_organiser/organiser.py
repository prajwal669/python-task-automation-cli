"""
organiser.py — Python Task Automation CLI Tool
================================================
Automates repetitive file management tasks:
  - Organise files in a directory by type/extension
  - Batch rename files with a prefix, suffix, or pattern
  - Generate a detailed report of directory contents

Usage:
  python organiser.py organise  --dir ./sample_files
  python organiser.py rename    --dir ./sample_files --prefix project_ --dry-run
  python organiser.py report    --dir ./sample_files --output report.txt
  python organiser.py clean     --dir ./sample_files --days 30 --dry-run
"""

import argparse
import os
import shutil
import logging
import json
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict


# ── Logging setup ─────────────────────────────────────────────────────────────

def setup_logger(log_file: str = "organiser.log", verbose: bool = False) -> logging.Logger:
    """Configure and return the application logger."""
    logger = logging.getLogger("file_organiser")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s  [%(levelname)s]  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


# ── Extension → category mapping ──────────────────────────────────────────────

CATEGORY_MAP = {
    "Images":     {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico"},
    "Videos":     {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"},
    "Audio":      {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"},
    "Documents":  {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".odt"},
    "Code":       {".py", ".js", ".ts", ".java", ".kt", ".c", ".cpp", ".h", ".css", ".html",
                   ".json", ".xml", ".yaml", ".yml", ".sh", ".bat", ".sql"},
    "Archives":   {".zip", ".tar", ".gz", ".rar", ".7z", ".bz2"},
    "Data":       {".csv", ".tsv", ".parquet", ".db", ".sqlite"},
    "Executables":{".exe", ".msi", ".deb", ".rpm", ".dmg"},
}


def get_category(extension: str) -> str:
    """Return the category name for a given file extension."""
    ext = extension.lower()
    for category, extensions in CATEGORY_MAP.items():
        if ext in extensions:
            return category
    return "Others"


# ── Core operations ───────────────────────────────────────────────────────────

def organise_files(directory: str, dry_run: bool, logger: logging.Logger) -> dict:
    """
    Move files into sub-folders by category (Images, Documents, Code, etc.).

    Args:
        directory: Path to the target directory.
        dry_run:   If True, only log what would happen — no files are moved.
        logger:    Application logger instance.

    Returns:
        Summary dict: {category: count_of_files_moved}
    """
    base = Path(directory).resolve()
    if not base.is_dir():
        logger.error(f"Directory not found: {base}")
        raise FileNotFoundError(f"Directory not found: {base}")

    summary = defaultdict(int)
    files = [f for f in base.iterdir() if f.is_file()]

    if not files:
        logger.info("No files found in the directory.")
        return dict(summary)

    logger.info(f"Found {len(files)} file(s) in '{base}'")

    for file_path in files:
        category = get_category(file_path.suffix)
        target_dir = base / category

        if not dry_run:
            target_dir.mkdir(exist_ok=True)
            dest = target_dir / file_path.name

            # Avoid overwriting: append a counter if name already exists
            counter = 1
            while dest.exists():
                stem = file_path.stem
                suffix = file_path.suffix
                dest = target_dir / f"{stem}_{counter}{suffix}"
                counter += 1

            shutil.move(str(file_path), str(dest))
            logger.debug(f"Moved: {file_path.name}  →  {category}/")
        else:
            logger.info(f"[DRY-RUN] Would move: {file_path.name}  →  {category}/")

        summary[category] += 1

    return dict(summary)


def batch_rename(
    directory: str,
    prefix: str,
    suffix: str,
    start_index: int,
    dry_run: bool,
    logger: logging.Logger
) -> list:
    """
    Batch rename all files in a directory.

    Naming pattern: {prefix}{index:03d}{suffix}{original_extension}
    Example with prefix='report_': report_001.pdf, report_002.jpg ...

    Args:
        directory:   Path to the target directory.
        prefix:      String prepended to each filename.
        suffix:      String appended before the extension.
        start_index: Starting integer for the counter.
        dry_run:     If True, only log planned renames.
        logger:      Application logger instance.

    Returns:
        List of (old_name, new_name) tuples.
    """
    base = Path(directory).resolve()
    if not base.is_dir():
        logger.error(f"Directory not found: {base}")
        raise FileNotFoundError(f"Directory not found: {base}")

    files = sorted([f for f in base.iterdir() if f.is_file()])
    if not files:
        logger.info("No files to rename.")
        return []

    renames = []
    for idx, file_path in enumerate(files, start=start_index):
        new_name = f"{prefix}{idx:03d}{suffix}{file_path.suffix}"
        new_path = base / new_name

        if not dry_run:
            file_path.rename(new_path)
            logger.debug(f"Renamed: {file_path.name}  →  {new_name}")
        else:
            logger.info(f"[DRY-RUN] Would rename: {file_path.name}  →  {new_name}")

        renames.append((file_path.name, new_name))

    logger.info(f"Rename complete. {len(renames)} file(s) processed.")
    return renames


def generate_report(directory: str, output_file: str, logger: logging.Logger) -> dict:
    """
    Scan a directory recursively and generate a detailed report.

    Report includes:
      - Total file count and combined size
      - Breakdown by category and extension
      - Largest 5 files
      - Duplicate files (by MD5 hash)

    Args:
        directory:   Path to scan.
        output_file: Path to write the report (.txt or .json).
        logger:      Application logger instance.

    Returns:
        Report data as a dict.
    """
    base = Path(directory).resolve()
    if not base.is_dir():
        logger.error(f"Directory not found: {base}")
        raise FileNotFoundError(f"Directory not found: {base}")

    all_files = list(base.rglob("*"))
    files_only = [f for f in all_files if f.is_file()]

    total_size = sum(f.stat().st_size for f in files_only)
    category_count = defaultdict(int)
    ext_count = defaultdict(int)
    hash_map = defaultdict(list)

    for f in files_only:
        cat = get_category(f.suffix)
        category_count[cat] += 1
        ext_count[f.suffix.lower() or "(no ext)"] += 1

        # MD5 hash for duplicate detection (first 8KB for speed)
        md5 = hashlib.md5()
        with open(f, "rb") as fh:
            md5.update(fh.read(8192))
        hash_map[md5.hexdigest()].append(str(f))

    duplicates = {h: paths for h, paths in hash_map.items() if len(paths) > 1}
    largest = sorted(files_only, key=lambda f: f.stat().st_size, reverse=True)[:5]

    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "directory": str(base),
        "total_files": len(files_only),
        "total_size_bytes": total_size,
        "total_size_human": _human_size(total_size),
        "by_category": dict(category_count),
        "by_extension": dict(ext_count),
        "largest_files": [
            {"name": f.name, "size": _human_size(f.stat().st_size), "path": str(f)}
            for f in largest
        ],
        "duplicate_groups": len(duplicates),
        "duplicates": duplicates,
    }

    output = Path(output_file)
    if output.suffix == ".json":
         with open(output, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
    else:
        _write_text_report(report, output)

    logger.info(f"Report saved to: {output}")
    return report


def clean_old_files(directory: str, days: int, dry_run: bool, logger: logging.Logger) -> list:
    """
    Identify (and optionally delete) files not modified in the last N days.

    Args:
        directory: Path to scan.
        days:      Age threshold in days.
        dry_run:   If True, only log — no deletions.
        logger:    Application logger instance.

    Returns:
        List of file paths that were (or would be) deleted.
    """
    base = Path(directory).resolve()
    if not base.is_dir():
        logger.error(f"Directory not found: {base}")
        raise FileNotFoundError(f"Directory not found: {base}")

    cutoff = datetime.now() - timedelta(days=days)
    old_files = []

    for f in base.rglob("*"):
        if not f.is_file():
            continue
        modified = datetime.fromtimestamp(f.stat().st_mtime)
        if modified < cutoff:
            old_files.append(f)
            if not dry_run:
                f.unlink()
                logger.debug(f"Deleted: {f}")
            else:
                logger.info(f"[DRY-RUN] Would delete: {f}  (last modified: {modified.date()})")

    logger.info(f"{len(old_files)} file(s) {'identified' if dry_run else 'deleted'} (older than {days} days).")
    return old_files


# ── Utilities ─────────────────────────────────────────────────────────────────

def _human_size(size_bytes: int) -> str:
    """Convert bytes to a human-readable string (KB, MB, GB)."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def _write_text_report(report: dict, output: Path) -> None:
    """Write a human-readable .txt report."""
    divider = "─" * 60
    lines = [
        "FILE ORGANISER — DIRECTORY REPORT",
        divider,
        f"Generated At : {report['generated_at']}",
        f"Directory    : {report['directory']}",
        f"Total Files  : {report['total_files']}",
        f"Total Size   : {report['total_size_human']}",
        "",
        "FILES BY CATEGORY",
        divider,
    ]
    for cat, count in sorted(report["by_category"].items(), key=lambda x: -x[1]):
        lines.append(f"  {cat:<20} {count} file(s)")

    lines += ["", "FILES BY EXTENSION", divider]
    for ext, count in sorted(report["by_extension"].items(), key=lambda x: -x[1]):
        lines.append(f"  {ext:<20} {count} file(s)")

    lines += ["", "LARGEST FILES (TOP 5)", divider]
    for item in report["largest_files"]:
        lines.append(f"  {item['size']:<12} {item['name']}")

    lines += ["", f"DUPLICATE GROUPS FOUND: {report['duplicate_groups']}", divider]
    for h, paths in report["duplicates"].items():
        lines.append(f"  Hash {h[:8]}...")
        for p in paths:
            lines.append(f"    → {p}")

    with open(output, "w") as fh:
        fh.write("\n".join(lines))


# ── CLI argument parser ───────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="organiser",
        description="Python Task Automation CLI Tool — file organisation, renaming, reporting & cleanup.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python organiser.py organise --dir ./downloads
  python organiser.py organise --dir ./downloads --dry-run
  python organiser.py rename   --dir ./photos --prefix holiday_ --dry-run
  python organiser.py rename   --dir ./photos --prefix img_ --suffix _final --start 10
  python organiser.py report   --dir ./project --output report.json
  python organiser.py clean    --dir ./tmp --days 30 --dry-run
        """
    )
    parser.add_argument("--verbose", action="store_true", help="Enable debug-level logging")
    parser.add_argument("--log",     default="organiser.log", help="Log file path (default: organiser.log)")

    subparsers = parser.add_subparsers(dest="command", required=True, title="Commands")

    # organise
    p_org = subparsers.add_parser("organise", help="Sort files into sub-folders by type")
    p_org.add_argument("--dir",     required=True, help="Directory to organise")
    p_org.add_argument("--dry-run", action="store_true", help="Preview without moving files")

    # rename
    p_ren = subparsers.add_parser("rename", help="Batch rename files with a prefix/suffix pattern")
    p_ren.add_argument("--dir",     required=True, help="Directory containing files to rename")
    p_ren.add_argument("--prefix",  default="file_", help="Prefix to add (default: file_)")
    p_ren.add_argument("--suffix",  default="",      help="Suffix before extension (default: empty)")
    p_ren.add_argument("--start",   type=int, default=1, help="Starting index (default: 1)")
    p_ren.add_argument("--dry-run", action="store_true", help="Preview without renaming")

    # report
    p_rep = subparsers.add_parser("report", help="Generate a directory analysis report")
    p_rep.add_argument("--dir",    required=True, help="Directory to analyse")
    p_rep.add_argument("--output", default="report.txt", help="Output file (.txt or .json)")

    # clean
    p_cln = subparsers.add_parser("clean", help="Remove files older than N days")
    p_cln.add_argument("--dir",     required=True, help="Directory to clean")
    p_cln.add_argument("--days",    type=int, required=True, help="Delete files not modified in this many days")
    p_cln.add_argument("--dry-run", action="store_true", help="Preview without deleting")

    return parser


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = build_parser()
    args = parser.parse_args()
    logger = setup_logger(log_file=args.log, verbose=args.verbose)

    logger.info(f"Command: {args.command}")

    try:
        if args.command == "organise":
            summary = organise_files(args.dir, args.dry_run, logger)
            print("\n── Organise Summary ──────────────────────────")
            for cat, count in sorted(summary.items()):
                print(f"  {cat:<20} {count} file(s) moved")
            print(f"  {'TOTAL':<20} {sum(summary.values())} file(s)")

        elif args.command == "rename":
            renames = batch_rename(args.dir, args.prefix, args.suffix, args.start, args.dry_run, logger)
            print(f"\n── Rename Summary ({'DRY-RUN' if args.dry_run else 'APPLIED'}) ──────────────")
            for old, new in renames:
                print(f"  {old:<35} →  {new}")

        elif args.command == "report":
            report = generate_report(args.dir, args.output, logger)
            print("\n── Report Summary ────────────────────────────")
            print(f"  Total Files   : {report['total_files']}")
            print(f"  Total Size    : {report['total_size_human']}")
            print(f"  Duplicates    : {report['duplicate_groups']} group(s)")
            print(f"  Report saved  : {args.output}")

        elif args.command == "clean":
            deleted = clean_old_files(args.dir, args.days, args.dry_run, logger)
            action = "Would delete" if args.dry_run else "Deleted"
            print(f"\n── Clean Summary ─────────────────────────────")
            print(f"  {action}: {len(deleted)} file(s) older than {args.days} days")

    except FileNotFoundError as e:
        logger.error(str(e))
        raise SystemExit(1)
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
