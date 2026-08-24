"""
StatSkill AI — Codebase Consolidation Script
Gathers all source code files from both `backend/` and `frontend/` into a single consolidated file (`consolidated_codebase.txt`).
"""

import os

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
OUTPUT_FILE = os.path.join(ROOT_DIR, "consolidated_codebase.txt")

# Directories to exclude from consolidation
EXCLUDE_DIRS = {
    "node_modules",
    ".next",
    "venv",
    "env",
    "__pycache__",
    ".git",
    "uploads",
    "dist",
    "build"
}

# File extensions to include
INCLUDE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".json", ".css", ".html", ".md", ".mjs"
}

# File names to exclude
EXCLUDE_FILES = {
    "package-lock.json",
    "statskill.db",
    "consolidated_codebase.txt",
    "consolidate.py"
}


def should_include_file(filename: str, filepath: str) -> bool:
    if filename in EXCLUDE_FILES:
        return False
    ext = os.path.splitext(filename)[1].lower()
    if ext not in INCLUDE_EXTENSIONS:
        return False
    return True


def consolidate():
    consolidated_content = []
    file_count = 0

    for root, dirs, files in os.walk(ROOT_DIR):
        # Modify dirs in-place to skip excluded directories
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]

        for file in sorted(files):
            if should_include_file(file, os.path.join(root, file)):
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, ROOT_DIR)
                
                try:
                    with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read()

                    header = f"\n{'=' * 80}\nFILE: {rel_path}\n{'=' * 80}\n\n"
                    consolidated_content.append(header + content + "\n")
                    file_count += 1
                except Exception as e:
                    print(f"Error reading {rel_path}: {e}")

    output_text = "".join(consolidated_content)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(output_text)

    print(f"Successfully consolidated {file_count} files into '{OUTPUT_FILE}'.")


if __name__ == "__main__":
    consolidate()
