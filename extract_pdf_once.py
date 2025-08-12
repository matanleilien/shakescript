"""Deprecated: Original PDF extraction no longer required.
This script is kept only for archival reference.
"""
from __future__ import annotations
from pathlib import Path
import hashlib
import json

try:
    from pdfminer.high_level import extract_text
except ImportError as e:
    raise SystemExit("pdfminer.six not installed. Run: pip install pdfminer.six") from e

BASE_DIR = Path(__file__).parent.resolve()
PDF_PATH = BASE_DIR / 'NADBAR.pdf'
RAW_MD = BASE_DIR / 'NADBAR_RAW.md'
RULES_PATH = BASE_DIR / 'data' / 'style_rules.json'


def main():
    if not PDF_PATH.exists():
        raise SystemExit(f"PDF not found: {PDF_PATH}")
    raw_text = extract_text(str(PDF_PATH))
    RAW_MD.write_text(raw_text, encoding='utf-8')
    sha = hashlib.sha256(PDF_PATH.read_bytes()).hexdigest()
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    guidelines = lines[:200]
    RULES_PATH.parent.mkdir(parents=True, exist_ok=True)
    RULES_PATH.write_text(json.dumps({
        "version": 1,
        "pdf_sha256": sha,
        "total_source_lines": len(lines),
        "guidelines": guidelines
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    print("Saved:")
    print(" -", RAW_MD)
    print(" -", RULES_PATH)
    print("SHA256:", sha)


if __name__ == '__main__':
    main()
