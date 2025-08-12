"""Validators based on Machine Rules extracted from NADBAR style guidelines."""
from __future__ import annotations
from typing import List, Dict, Iterable
import re

FORBIDDEN_WORDS = {"סבבה","יאללה","חחח","אממ","כאילו","וואו","מגניב"}
ALLOWED_PROCEDURE = {"רות","עבור","סוף","האשר","אמור שנית","המתן","דרכך ל...","עד כאן","חיובי","שלילי"}
REGEX_ALLOWED_CHARS = re.compile(r'^[א-ת0-9 :,\.\-]+$')

class ValidationIssue:
    def __init__(self, kind: str, message: str, line: str):
        self.kind = kind
        self.message = message
        self.line = line
    def __repr__(self) -> str:
        return f"ValidationIssue(kind={self.kind}, message={self.message})"


def validate_transmission_line(line: str, known_callsigns: Iterable[str]) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    # callsign prefix check
    parts = line.split(':',1)
    if len(parts) != 2:
        issues.append(ValidationIssue('format','Missing colon separator', line))
        return issues
    call, rest = parts[0].strip(), parts[1].strip()
    if call not in known_callsigns:
        issues.append(ValidationIssue('callsign','Unknown callsign', line))
    # forbidden words
    lw = rest.split()
    for w in lw:
        if w in FORBIDDEN_WORDS:
            issues.append(ValidationIssue('forbidden','Forbidden word', line))
    # word count
    wc = len(lw)
    if wc < 3:
        issues.append(ValidationIssue('length','Too few words', line))
    if wc > 12:
        issues.append(ValidationIssue('length','Too many words', line))
    # char length
    if len(rest) > 90:
        issues.append(ValidationIssue('length','Too many characters', line))
    # allowed chars
    if not REGEX_ALLOWED_CHARS.match(line):
        issues.append(ValidationIssue('chars','Illegal characters', line))
    return issues


def validate_script_lines(lines: List[str], known_callsigns: List[str]) -> Dict[str, List[ValidationIssue]]:
    return {ln: validate_transmission_line(ln, known_callsigns) for ln in lines}
