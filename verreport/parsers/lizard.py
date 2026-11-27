"""Lizard XML(cppncss 형식) 파서. 함수 라인 수는 NCSS(주석 제외 라인)를 사용한다."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

from ..model import LizardFile, LizardFunc, norm_path

_NAME = re.compile(r"^(?P<name>.*) at (?P<file>.*):(?P<line>\d+)$")


def _vals(item) -> list[int]:
    return [int(float(v.text)) for v in item.findall("value")]


def parse_lizard(path: Path) -> tuple[list[LizardFunc], list[LizardFile]]:
    if not path.exists():
        return [], []
    funcs: list[LizardFunc] = []
    files: list[LizardFile] = []
    for m in ET.parse(path).getroot().iter("measure"):
        if m.get("type") == "Function":
            for it in m.findall("item"):
                g = _NAME.match(it.get("name") or "")
                v = _vals(it)
                if g and len(v) >= 3:
                    funcs.append(LizardFunc(g["name"], norm_path(g["file"]), int(g["line"]), v[1], v[2]))
        elif m.get("type") == "File":
            for it in m.findall("item"):
                v = _vals(it)
                if len(v) >= 4:
                    files.append(LizardFile(norm_path(it.get("name") or ""), v[1], v[2], v[3]))
    return funcs, files
