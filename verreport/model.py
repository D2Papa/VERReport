"""도구 공통 데이터 모델."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePosixPath


def norm_path(path: str, strip_prefixes: tuple[str, ...] = ("/work/",)) -> str:
    """절대 경로(컨테이너 /work 등)를 프로젝트 상대 경로로 정규화한다."""
    p = path.replace("\\", "/")
    for pre in strip_prefixes:
        if p.startswith(pre):
            p = p[len(pre):]
    return p


def module_of(path: str) -> str:
    """`src/<module>/...` 형태면 <module>, 아니면 최상위 디렉터리명을 모듈로 본다."""
    parts = PurePosixPath(path).parts
    if len(parts) >= 3 and parts[0] in ("src", "test"):
        return parts[1]
    if len(parts) >= 2:
        return parts[0]
    return "(root)"


@dataclass
class TestCase:
    suite: str          # 리포트 스위트 (tdd/unit/...)
    cls: str            # gtest testsuite 이름
    name: str
    file: str
    line: int
    status: str         # passed | failed | skipped
    time: float
    message: str = ""


@dataclass
class TestReport:
    cases: list[TestCase] = field(default_factory=list)
    timestamps: list[str] = field(default_factory=list)

    def count(self, status: str) -> int:
        return sum(1 for c in self.cases if c.status == status)


@dataclass
class FuncCov:
    name: str
    line: int
    hits: int
    lines_total: int
    lines_covered: int


@dataclass
class FileCov:
    suite: str
    path: str
    lines: tuple[int, int] = (0, 0)       # (covered, total)
    functions: tuple[int, int] = (0, 0)
    branches: tuple[int, int] = (0, 0)
    mcdc: tuple[int, int] = (0, 0)
    uncovered_lines: list[int] = field(default_factory=list)
    funcs: list[FuncCov] = field(default_factory=list)

    @property
    def module(self) -> str:
        return module_of(self.path)


@dataclass
class CppcheckIssue:
    id: str
    severity: str
    msg: str
    file: str
    line: int


@dataclass
class LizardFunc:
    name: str
    file: str
    line: int
    nloc: int
    ccn: int


@dataclass
class LizardFile:
    path: str
    nloc: int
    ccn: int
    functions: int
