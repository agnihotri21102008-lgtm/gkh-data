"""PII guard asserting shards never contain worker names, job card IDs, or Aadhaar numbers."""

from __future__ import annotations

import re
from typing import Any

DISALLOWED_KEYS = {
    "workername",
    "applicantname",
    "headname",
    "fathername",
    "husbandname",
    "jobcardno",
    "jobcardnumber",
    "job_card_no",
    "aadhaar",
    "aadhar",
    "uid",
    "bankaccount",
    "accountno",
    "ifsc",
    "mobileno",
    "phonenumber",
    "phone",
    "email",
}

_JOBCARD_RE = re.compile(r"\b[A-Z]{2}-\d{2}-\d{3}-\d{3,}-\d+/\d+\b")
_AADHAAR_RE = re.compile(r"\b\d{12}\b")
_IFSC_RE = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")


def scan_for_pii(obj: Any, path: str = "$") -> list[str]:
    """Return a list of PII violation descriptions (empty if clean)."""
    violations: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            norm_k = re.sub(r"[^a-z0-9_]", "", k.lower())
            if norm_k in DISALLOWED_KEYS:
                violations.append(f"{path}.{k}: disallowed PII key")
            violations.extend(scan_for_pii(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            violations.extend(scan_for_pii(item, f"{path}[{idx}]"))
    elif isinstance(obj, str):
        if _JOBCARD_RE.search(obj):
            violations.append(f"{path}: job card ID pattern detected")
        if _AADHAAR_RE.search(obj):
            violations.append(f"{path}: 12-digit Aadhaar-like string detected")
        if _IFSC_RE.search(obj):
            violations.append(f"{path}: IFSC code pattern detected")
    return violations
