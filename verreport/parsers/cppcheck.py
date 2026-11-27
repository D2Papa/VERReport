"""Cppcheck XML(version 2) 파서."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from ..model import CppcheckIssue, norm_path


def parse_cppcheck(path: Path) -> list[CppcheckIssue]:
    if not path.exists():
        return []
    issues = []
    for e in ET.parse(path).getroot().iter("error"):
        loc = e.find("location")
        issues.append(CppcheckIssue(
            id=e.get("id") or "",
            severity=e.get("severity") or "",
            msg=e.get("msg") or e.get("verbose") or "",
            file=norm_path(loc.get("file")) if loc is not None else "",
            line=int(loc.get("line") or 0) if loc is not None else 0,
        ))
    return issues
