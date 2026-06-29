"""
demo.py — End-to-end demonstration of organiser.py
Run:  python demo.py
"""

import os
import shutil
import tempfile
import subprocess
import sys
from pathlib import Path

# Create a temporary sample directory
sample_dir = tempfile.mkdtemp(prefix="organiser_demo_")
print(f"\n📁 Demo directory created: {sample_dir}\n")

files = [
    ("photo1.jpg",     "fake image data 1"),
    ("photo2.png",     "fake image data 2"),
    ("notes.txt",      "some text notes"),
    ("report.pdf",     "pdf file content"),
    ("script.py",      "print('hello world')"),
    ("data.csv",       "col1,col2\n1,2\n3,4"),
    ("backup.zip",     "compressed data"),
    ("app.js",         "console.log('hello')"),
    ("duplicate1.txt", "same content here"),
    ("duplicate2.txt", "same content here"),
]

for name, content in files:
    (Path(sample_dir) / name).write_text(content)

print(f"✅ Created {len(files)} sample files\n")
print("─" * 55)

python = sys.executable
organiser = str(Path(__file__).parent / "organiser.py")

def run(args):
    print(f"\n$ python organiser.py {' '.join(args[2:])}")
    print("─" * 55)
    subprocess.run(args)

# 1. Report
run([python, organiser, "report",
     "--dir", sample_dir,
     "--output", str(Path(sample_dir) / "report.json")])

# 2. Organise dry-run
run([python, organiser, "organise", "--dir", sample_dir, "--dry-run"])

# 3. Organise for real
run([python, organiser, "organise", "--dir", sample_dir])

# 4. Rename Code sub-folder
code_dir = str(Path(sample_dir) / "Code")
if Path(code_dir).exists():
    run([python, organiser, "rename", "--dir", code_dir, "--prefix", "project_", "--dry-run"])
    run([python, organiser, "rename", "--dir", code_dir, "--prefix", "project_"])

print("\n\n✅ Demo complete.")
print(f"   Directory: {sample_dir}\n")
