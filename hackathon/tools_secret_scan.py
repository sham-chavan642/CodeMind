"""Fail if obvious API-key material is checked into the project."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"tvly-[A-Za-z0-9_-]{20,}"),
]
EXCLUDED = {".git", "__pycache__", ".pytest_cache", "venv", ".venv", "env"}

for path in ROOT.rglob("*"):
    if not path.is_file() or any(part in EXCLUDED for part in path.parts):
        continue
    if path.name == ".env":
        raise SystemExit("Refusing to ship a .env file.")
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    for pattern in PATTERNS:
        if pattern.search(text):
            raise SystemExit(f"Potential credential found in {path}")
print("Secret scan passed.")
