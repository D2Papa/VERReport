"""Google Test JUnit/XML 결과 파서."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from ..model import TestCase, TestReport, norm_path


def parse_gtest_file(path: Path, suite: str, report: TestReport) -> None:
    root = ET.parse(path).getroot()
    if root.get("timestamp"):
        report.timestamps.append(root.get("timestamp"))
    for ts in root.iter("testsuite"):
        for tc in ts.findall("testcase"):
            failures = tc.findall("failure") + tc.findall("error")
            if failures:
                status = "failed"
                message = "\n".join((f.get("message") or f.text or "").strip() for f in failures)
            elif tc.get("status") == "notrun" or tc.get("result") == "skipped" or tc.find("skipped") is not None:
                status, message = "skipped", ""
            else:
                status, message = "passed", ""
            report.cases.append(TestCase(
                suite=suite,
                cls=tc.get("classname") or ts.get("name") or "",
                name=tc.get("name") or "",
                file=norm_path(tc.get("file") or ""),
                line=int(tc.get("line") or 0),
                status=status,
                time=float(tc.get("time") or 0),
                message=message,
            ))


def parse_gtest_dir(directory: Path) -> TestReport:
    """`<directory>/*.xml` 각각을 하나의 스위트로 읽는다."""
    report = TestReport()
    if directory.is_dir():
        for f in sorted(directory.glob("*.xml")):
            parse_gtest_file(f, f.stem, report)
    return report
