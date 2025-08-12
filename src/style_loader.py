"""Utilities for extracting and hashing NADBAR.pdf and producing style rules.

Initial version: extracts raw PDF text and saves an .md copy (verbatim), then
creates a distilled guidelines JSON (placeholder heuristics for now).
"""
from __future__ import annotations
from pathlib import Path
import hashlib
import json
from typing import List, Dict

from pdfminer.high_level import extract_text

PDF_FILENAME = 'NADBAR.pdf'
RAW_MD_FILENAME = 'NADBAR_RAW.md'
GUIDELINES_JSON = 'data/style_rules.json'


def pdf_path(base: Path) -> Path:
    return base / PDF_FILENAME


def compute_sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_pdf_to_md(base_dir: Path) -> Path:
    pdf_p = pdf_path(base_dir)
    text = extract_text(str(pdf_p))
    # Save verbatim as markdown (no modifications)
    md_path = base_dir / RAW_MD_FILENAME
    md_path.write_text(text, encoding='utf-8')
    return md_path


def distill_guidelines(raw_text: str) -> Dict[str, List[str]]:
    """Heuristic placeholder: split lines, keep non-empty, treat as bullet candidates.
    Later: smarter parsing of sections / headings.
    """
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    # Limit to first 200 lines for initial guideline list to avoid noise
    sample = lines[:200]
    return {
        "version": 1,
        "total_source_lines": len(lines),
        "guidelines": sample,
    }


def build_style_rules(base_dir: Path) -> Path:
    pdf_p = pdf_path(base_dir)
    raw_bytes = pdf_p.read_bytes()
    sha = compute_sha256_bytes(raw_bytes)
    text = extract_text(str(pdf_p))
    # Ensure raw md saved
    md_path = base_dir / RAW_MD_FILENAME
    if not md_path.exists():
        md_path.write_text(text, encoding='utf-8')
    rules = distill_guidelines(text)
    rules['pdf_sha256'] = sha
    out_path = base_dir / GUIDELINES_JSON
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rules, ensure_ascii=False, indent=2), encoding='utf-8')
    return out_path

if __name__ == '__main__':
    base = Path(__file__).resolve().parent.parent
    build_style_rules(base)
    print("Extracted PDF and generated style rules.")

"""Deprecated: PDF style loader no longer in use.
Retained as placeholder; style now sourced from style_guidelines_NADBAR.md directly.
"""

# No operational code; kept for historical reference.
