"""명령행 진입점: python -m verreport --reports <dir> --out <dir>"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from .aggregate import Results
from .config import load_config
from .parsers import parse_coverage_dir, parse_cppcheck, parse_gtest_dir, parse_lizard
from .render import render_all


def build_info(tests, override_time: str | None, number: str | None) -> dict:
    """빌드 시각: --build-time > gtest XML 최초 timestamp > 현재 시각."""
    t = override_time or (min(tests.timestamps) if tests.timestamps else None)
    if t:
        t = t.replace("T", " ")
    else:
        t = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {"time": t, "number": number or os.environ.get("BUILD_NUMBER")}


def collect(reports: Path, cfg: dict) -> Results:
    funcs, files = parse_lizard(reports / "lizard.xml")
    return Results(
        tests=parse_gtest_dir(reports / "test"),
        coverage=parse_coverage_dir(reports / "coverage"),
        cppcheck=parse_cppcheck(reports / "cppcheck.xml"),
        lizard_funcs=funcs, lizard_files=files, cfg=cfg,
    ).evaluate()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="verreport", description="Verification 결과 HTML 리포트 생성")
    ap.add_argument("--reports", required=True, type=Path, help="reports 디렉터리 (test/, coverage/, cppcheck.xml, lizard.xml)")
    ap.add_argument("--out", default=Path("out"), type=Path, help="HTML 출력 디렉터리 (기본: out)")
    ap.add_argument("--config", type=Path, default=None, help="임계값 설정 JSON (기본: ./config.json 이 있으면 사용)")
    ap.add_argument("--build-time", help='빌드 시각 문자열 덮어쓰기 (예: "2026-11-27 11:25:24")')
    ap.add_argument("--build-number", help="빌드 번호 (기본: 환경변수 BUILD_NUMBER)")
    ap.add_argument("--fail-on-violation", action="store_true", help="판정이 FAIL 이면 종료 코드 1 반환")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows 콘솔 한글 깨짐 방지

    if not a.reports.is_dir():
        print(f"reports 디렉터리를 찾을 수 없습니다: {a.reports}", file=sys.stderr)
        return 2
    cfg = load_config(a.config or Path("config.json"))
    res = collect(a.reports, cfg)
    build = build_info(res.tests, a.build_time, a.build_number)
    written = render_all(res, build, a.out)
    print(f"생성 완료: {a.out / 'index.html'} ({len(written)} 페이지)")
    print("판정: " + ", ".join(f"{k}={'PASS' if v else 'FAIL'}" for k, v in res.verdict.items()))
    return 1 if (a.fail_on_violation and not res.overall_pass) else 0


if __name__ == "__main__":
    sys.exit(main())
