# 🗂️ Python Task Automation CLI Tool

A command-line utility that automates repetitive file management tasks — built with clean, modular Python following PEP 8 standards.

---

## ✨ Features

| Command | What it does |
|---|---|
| `organise` | Sorts files into sub-folders by type (Images, Code, Documents, etc.) |
| `rename` | Batch renames files with a custom prefix, suffix, and index |
| `report` | Generates a full directory analysis report (`.txt` or `.json`) |
| `clean` | Deletes files older than N days |

All commands support a `--dry-run` flag — preview what will happen before committing any changes.

---

## 🚀 Quick Start

```bash
# Clone the repo
git clone https://github.com/prajwal669/python-task-automation-cli.git
cd python-task-automation-cli

# No external dependencies — uses Python standard library only
python organiser.py --help
```

---

## 📖 Usage Examples

### Organise files by type
```bash
# Sort everything in ~/Downloads into sub-folders
python organiser.py organise --dir ~/Downloads

# Preview first (recommended)
python organiser.py organise --dir ~/Downloads --dry-run
```

**Before:**
```
Downloads/
  photo.jpg
  resume.pdf
  script.py
  archive.zip
```

**After:**
```
Downloads/
  Images/    → photo.jpg
  Documents/ → resume.pdf
  Code/      → script.py
  Archives/  → archive.zip
```

---

### Batch rename files
```bash
# Rename all files: holiday_001.jpg, holiday_002.jpg ...
python organiser.py rename --dir ./photos --prefix holiday_ --dry-run
python organiser.py rename --dir ./photos --prefix holiday_

# With suffix and custom start index
python organiser.py rename --dir ./reports --prefix report_ --suffix _final --start 10
# → report_010_final.pdf, report_011_final.docx ...
```

---

### Generate a directory report
```bash
# Text report
python organiser.py report --dir ./project --output report.txt

# JSON report (great for scripting / dashboards)
python organiser.py report --dir ./project --output report.json
```

**Sample output:**
```
FILE ORGANISER — DIRECTORY REPORT
────────────────────────────────────────────────────────────
Generated At : 2025-08-15 10:30:22
Directory    : /home/user/project
Total Files  : 47
Total Size   : 12.3 MB

FILES BY CATEGORY
────────────────────────────────────────────────────────────
  Code                 23 file(s)
  Documents            12 file(s)
  Images                8 file(s)
  Others                4 file(s)

DUPLICATE GROUPS FOUND: 2
```

---

### Clean old files
```bash
# Preview files not modified in 30+ days
python organiser.py clean --dir ./tmp --days 30 --dry-run

# Actually delete them
python organiser.py clean --dir ./tmp --days 30
```

---

## 🧪 Running Tests

```bash
# Using unittest (no external packages needed)
python -m unittest test_organiser.py -v

# Using pytest
pip install pytest
pytest test_organiser.py -v
```

**Test coverage:**
- `get_category` — extension mapping, case-insensitivity, edge cases
- `organise_files` — correct categorisation, dry-run, collision handling
- `batch_rename` — prefix/suffix, start index, dry-run
- `generate_report` — file counts, JSON validity, duplicate detection
- `clean_old_files` — age-based deletion, dry-run safety
- `_human_size` — B / KB / MB / GB formatting

---

## 🏗️ Project Structure

```
python-task-automation-cli/
├── organiser.py        # Main application — all commands + CLI parser
├── test_organiser.py   # Unit tests (unittest, no dependencies)
└── README.md
```

---

## 🛠️ Tech Stack

| Tool | Purpose |
|---|---|
| `argparse` | Clean CLI argument parsing with subcommands |
| `pathlib` | Modern, cross-platform file system operations |
| `shutil` | File move/copy operations |
| `logging` | Structured runtime logs (console + file) |
| `hashlib` | MD5-based duplicate file detection |
| `json` | Structured report output |
| `unittest` | Unit testing with no external dependencies |

**Zero external dependencies** — runs on any system with Python 3.8+.

---

## 💡 Why this project

Built to demonstrate:
- Writing **clean, modular, PEP 8-compliant Python** code
- Proper **SDLC practices** — docstrings, logging, error handling, tests
- **CLI design** using argparse with subcommands and help text
- **Git-based** collaborative development workflow

---

## 📄 License

MIT License — free to use and modify.
