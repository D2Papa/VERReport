"""파싱 결과를 모듈/파일/함수 단위로 집계하고 임계값 판정을 수행한다."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .model import CppcheckIssue, FileCov, LizardFile, LizardFunc, TestReport

METRICS = ("lines", "functions", "branches", "mcdc")


def pct(covered: int, total: int) -> float | None:
    """total 이 0이면 None(해당 없음)."""
    return None if total == 0 else covered * 100.0 / total


def sum_pairs(items, attr: str) -> tuple[int, int]:
    c = t = 0
    for it in items:
        a, b = getattr(it, attr)
        c += a
        t += b
    return c, t


@dataclass
class Results:
    tests: TestReport
    coverage: list[FileCov]
    cppcheck: list[CppcheckIssue]
    lizard_funcs: list[LizardFunc]
    lizard_files: list[LizardFile]
    cfg: dict
    verdict: dict = field(default_factory=dict)      # tool -> bool(pass)
    cov_suites: list[str] = field(default_factory=list)

    # ---- Lizard ----
    def lizard_violations(self) -> list[LizardFunc]:
        lim = self.cfg["lizard"]
        return sorted((f for f in self.lizard_funcs
                       if f.ccn > lim["max_ccn"] or f.nloc > lim["max_nloc"]),
                      key=lambda f: (-f.ccn, -f.nloc))

    # ---- Coverage ----
    def cov_by_suite(self) -> dict[str, list[FileCov]]:
        d: dict[str, list[FileCov]] = defaultdict(list)
        for f in self.coverage:
            d[f.suite].append(f)
        return dict(d)

    def cov_totals(self, files: list[FileCov]) -> dict[str, tuple[int, int]]:
        return {m: sum_pairs(files, m) for m in METRICS}

    def cov_by_module(self, files: list[FileCov]) -> dict[str, list[FileCov]]:
        d: dict[str, list[FileCov]] = defaultdict(list)
        for f in files:
            d[f.module].append(f)
        return dict(sorted(d.items()))

    def cov_failed_metrics(self, totals: dict[str, tuple[int, int]]) -> list[str]:
        bad = []
        for m, goal in self.cfg["coverage"].items():
            if goal is None or m not in totals:
                continue
            p = pct(*totals[m])
            if p is not None and p < goal:
                bad.append(m)
        return bad

    # ---- Cppcheck ----
    def cppcheck_by_severity(self) -> dict[str, int]:
        d: dict[str, int] = defaultdict(int)
        for i in self.cppcheck:
            d[i.severity] += 1
        return dict(d)

    def cppcheck_blocking(self) -> list[CppcheckIssue]:
        fail_on = set(self.cfg["cppcheck"]["fail_on"])
        return [i for i in self.cppcheck if i.severity in fail_on]

    def evaluate(self) -> "Results":
        self.cov_suites = sorted(self.cov_by_suite())
        cov_ok = all(not self.cov_failed_metrics(self.cov_totals(fs))
                     for fs in self.cov_by_suite().values())
        self.verdict = {
            "gtest": self.tests.count("failed") == 0,
            "coverage": cov_ok,
            "cppcheck": not self.cppcheck_blocking(),
            "lizard": not self.lizard_violations(),
        }
        return self

    @property
    def overall_pass(self) -> bool:
        return all(self.verdict.values())
