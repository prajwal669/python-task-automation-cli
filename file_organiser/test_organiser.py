"""
test_organiser.py — Unit tests for organiser.py
================================================
Run:
  python -m pytest test_organiser.py -v
  python -m unittest test_organiser.py  (no pytest needed)
"""

import unittest
import os
import shutil
import json
import tempfile
import logging
from pathlib import Path

# Import the module under test
from organiser import (
    get_category,
    organise_files,
    batch_rename,
    generate_report,
    clean_old_files,
    _human_size,
    setup_logger,
)

# Silence the logger during tests
logging.disable(logging.CRITICAL)


# ── Helpers ────────────────────────────────────────────────────────────────────

def make_logger() -> logging.Logger:
    """Return a silent logger for use in tests."""
    logger = logging.getLogger("test_silent")
    logger.addHandler(logging.NullHandler())
    return logger


def create_sample_files(directory: Path, names: list) -> None:
    """Create empty files with the given names inside directory."""
    for name in names:
        (directory / name).write_text(f"content of {name}")


# ── get_category ───────────────────────────────────────────────────────────────

class TestGetCategory(unittest.TestCase):

    def test_image_extensions(self):
        for ext in [".jpg", ".jpeg", ".png", ".gif", ".svg"]:
            self.assertEqual(get_category(ext), "Images", f"Failed for {ext}")

    def test_code_extensions(self):
        for ext in [".py", ".js", ".kt", ".java", ".sql"]:
            self.assertEqual(get_category(ext), "Code", f"Failed for {ext}")

    def test_document_extensions(self):
        for ext in [".pdf", ".docx", ".txt", ".xlsx"]:
            self.assertEqual(get_category(ext), "Documents", f"Failed for {ext}")

    def test_archive_extensions(self):
        for ext in [".zip", ".tar", ".gz", ".rar"]:
            self.assertEqual(get_category(ext), "Archives", f"Failed for {ext}")

    def test_unknown_extension(self):
        self.assertEqual(get_category(".xyz"), "Others")
        self.assertEqual(get_category(".unknown123"), "Others")

    def test_case_insensitive(self):
        self.assertEqual(get_category(".JPG"), "Images")
        self.assertEqual(get_category(".PY"), "Code")
        self.assertEqual(get_category(".PDF"), "Documents")

    def test_no_extension(self):
        self.assertEqual(get_category(""), "Others")


# ── organise_files ─────────────────────────────────────────────────────────────

class TestOrganiseFiles(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.logger = make_logger()

    def tearDown(self):
        shutil.rmtree(self.tmpdir)

    def test_files_moved_to_correct_categories(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["photo.jpg", "script.py", "notes.txt", "archive.zip"])

        summary = organise_files(self.tmpdir, dry_run=False, logger=self.logger)

        # Files should exist in sub-folders
        self.assertTrue((base / "Images" / "photo.jpg").exists())
        self.assertTrue((base / "Code" / "script.py").exists())
        self.assertTrue((base / "Documents" / "notes.txt").exists())
        self.assertTrue((base / "Archives" / "archive.zip").exists())

        # Original files should no longer be in root
        self.assertFalse((base / "photo.jpg").exists())
        self.assertFalse((base / "script.py").exists())

    def test_summary_counts_are_correct(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["a.jpg", "b.jpg", "c.py"])
        summary = organise_files(self.tmpdir, dry_run=False, logger=self.logger)
        self.assertEqual(summary.get("Images"), 2)
        self.assertEqual(summary.get("Code"), 1)

    def test_dry_run_does_not_move_files(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["photo.jpg", "script.py"])
        organise_files(self.tmpdir, dry_run=True, logger=self.logger)

        # Files must still be in root after dry-run
        self.assertTrue((base / "photo.jpg").exists())
        self.assertTrue((base / "script.py").exists())
        self.assertFalse((base / "Images").exists())

    def test_empty_directory_returns_empty_summary(self):
        summary = organise_files(self.tmpdir, dry_run=False, logger=self.logger)
        self.assertEqual(summary, {})

    def test_duplicate_filename_does_not_overwrite(self):
        base = Path(self.tmpdir)
        # Pre-create the destination to simulate name collision
        (base / "Images").mkdir()
        (base / "Images" / "photo.jpg").write_text("original")
        (base / "photo.jpg").write_text("new version")

        organise_files(self.tmpdir, dry_run=False, logger=self.logger)

        # Both files should exist (original + renamed copy)
        images = list((base / "Images").glob("*.jpg"))
        self.assertEqual(len(images), 2)

    def test_invalid_directory_raises(self):
        with self.assertRaises(FileNotFoundError):
            organise_files("/nonexistent/path/xyz", dry_run=False, logger=self.logger)


# ── batch_rename ───────────────────────────────────────────────────────────────

class TestBatchRename(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.logger = make_logger()

    def tearDown(self):
        shutil.rmtree(self.tmpdir)

    def test_files_renamed_with_prefix(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["a.jpg", "b.jpg", "c.jpg"])

        batch_rename(self.tmpdir, prefix="img_", suffix="", start_index=1,
                     dry_run=False, logger=self.logger)

        renamed = sorted(f.name for f in base.iterdir())
        self.assertIn("img_001.jpg", renamed)
        self.assertIn("img_002.jpg", renamed)
        self.assertIn("img_003.jpg", renamed)

    def test_files_renamed_with_suffix(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["doc.pdf"])

        batch_rename(self.tmpdir, prefix="file_", suffix="_final", start_index=1,
                     dry_run=False, logger=self.logger)

        self.assertTrue((base / "file_001_final.pdf").exists())

    def test_start_index_is_respected(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["x.txt"])

        batch_rename(self.tmpdir, prefix="report_", suffix="", start_index=10,
                     dry_run=False, logger=self.logger)

        self.assertTrue((base / "report_010.txt").exists())

    def test_dry_run_does_not_rename(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["original.txt"])

        batch_rename(self.tmpdir, prefix="new_", suffix="", start_index=1,
                     dry_run=True, logger=self.logger)

        self.assertTrue((base / "original.txt").exists())
        self.assertFalse((base / "new_001.txt").exists())

    def test_returns_correct_rename_pairs(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["file.csv"])

        renames = batch_rename(self.tmpdir, prefix="data_", suffix="", start_index=1,
                               dry_run=False, logger=self.logger)

        self.assertEqual(len(renames), 1)
        self.assertEqual(renames[0][1], "data_001.csv")

    def test_empty_directory_returns_empty_list(self):
        result = batch_rename(self.tmpdir, prefix="x_", suffix="", start_index=1,
                              dry_run=False, logger=self.logger)
        self.assertEqual(result, [])


# ── generate_report ────────────────────────────────────────────────────────────

class TestGenerateReport(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.logger = make_logger()

    def tearDown(self):
        shutil.rmtree(self.tmpdir)

    def test_report_counts_files_correctly(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["a.jpg", "b.py", "c.txt"])
        out = os.path.join(self.tmpdir, "report.json")

        report = generate_report(self.tmpdir, out, self.logger)

        self.assertEqual(report["total_files"], 3)  # a.jpg, b.py, c.txt

    def test_json_report_is_valid(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["test.py", "data.csv"])
        out = os.path.join(self.tmpdir, "report.json")

        generate_report(self.tmpdir, out, self.logger)

        with open(out) as f:
            data = json.load(f)

        self.assertIn("total_files", data)
        self.assertIn("by_category", data)
        self.assertIn("largest_files", data)
        self.assertIn("duplicate_groups", data)

    def test_txt_report_is_created(self):
        base = Path(self.tmpdir)
        create_sample_files(base, ["sample.txt"])
        out = os.path.join(self.tmpdir, "report.txt")

        generate_report(self.tmpdir, out, self.logger)

        self.assertTrue(os.path.exists(out))
        content = open(out).read()
        self.assertIn("FILE ORGANISER", content)
        self.assertIn("Total Files", content)

    def test_detects_duplicate_files(self):
        base = Path(self.tmpdir)
        # Same content → same MD5 → duplicate
        (base / "dup1.txt").write_text("identical content")
        (base / "dup2.txt").write_text("identical content")
        out = os.path.join(self.tmpdir, "report.json")

        report = generate_report(self.tmpdir, out, self.logger)
        self.assertGreaterEqual(report["duplicate_groups"], 1)


# ── clean_old_files ────────────────────────────────────────────────────────────

class TestCleanOldFiles(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.logger = make_logger()

    def tearDown(self):
        shutil.rmtree(self.tmpdir)

    def test_dry_run_does_not_delete(self):
        base = Path(self.tmpdir)
        f = base / "old_file.txt"
        f.write_text("data")

        # Set mtime to 40 days ago
        import time
        old_time = time.time() - (40 * 86400)
        os.utime(f, (old_time, old_time))

        result = clean_old_files(self.tmpdir, days=30, dry_run=True, logger=self.logger)
        self.assertEqual(len(result), 1)
        self.assertTrue(f.exists())   # file must still exist

    def test_new_files_are_not_deleted(self):
        base = Path(self.tmpdir)
        f = base / "new_file.txt"
        f.write_text("data")           # mtime = now

        result = clean_old_files(self.tmpdir, days=30, dry_run=False, logger=self.logger)
        self.assertEqual(len(result), 0)
        self.assertTrue(f.exists())

    def test_old_files_are_deleted(self):
        import time
        base = Path(self.tmpdir)
        f = base / "stale.log"
        f.write_text("old log")

        old_time = time.time() - (60 * 86400)  # 60 days ago
        os.utime(f, (old_time, old_time))

        result = clean_old_files(self.tmpdir, days=30, dry_run=False, logger=self.logger)
        self.assertEqual(len(result), 1)
        self.assertFalse(f.exists())


# ── _human_size ────────────────────────────────────────────────────────────────

class TestHumanSize(unittest.TestCase):

    def test_bytes(self):
        self.assertEqual(_human_size(512), "512.0 B")

    def test_kilobytes(self):
        self.assertIn("KB", _human_size(2048))

    def test_megabytes(self):
        self.assertIn("MB", _human_size(1024 * 1024 * 5))

    def test_gigabytes(self):
        self.assertIn("GB", _human_size(1024 ** 3 * 2))


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    unittest.main(verbosity=2)
