"""llvm-cov 결과 파서 (summary.json + coverage.lcov)."""
from __future__ import annotations

import json
from pathlib import Path

from ..model import FileCov, FuncCov, norm_path


def _pair(d: dict | None) -> tuple[int, int]:
    d = d or {}
    return int(d.get("covered", 0)), int(d.get("count", 0))


def parse_lcov(path: Path) -> dict[str, dict]:
    """파일별 {funcs: {name: [line, hits]}, da: {line: hits}}."""
    files: dict[str, dict] = {}
    cur: dict | None = None
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        tag, _, val = raw.partition(":")
        if tag == "SF":
            cur = {"funcs": {}, "da": {}}
            files[norm_path(val)] = cur
        elif cur is None:
            continue
        elif tag == "FN":
            line, _, name = val.partition(",")
            cur["funcs"][name] = [int(line), 0]
        elif tag == "FNDA":
            hits, _, name = val.partition(",")
            if name in cur["funcs"]:
                cur["funcs"][name][1] = int(hits)
        elif tag == "DA":
            parts = val.split(",")
            cur["da"][int(parts[0])] = int(parts[1])
    return files


def _function_cov(info: dict) -> list[FuncCov]:
    """함수 시작 라인 ~ 다음 함수 시작 직전까지를 해당 함수의 라인 범위로 근사한다."""
    funcs = sorted((line, name, hits) for name, (line, hits) in info["funcs"].items())
    out = []
    for i, (line, name, hits) in enumerate(funcs):
        end = funcs[i + 1][0] if i + 1 < len(funcs) else 10**9
        rng = [h for ln, h in info["da"].items() if line <= ln < end]
        out.append(FuncCov(name, line, hits, len(rng), sum(1 for h in rng if h > 0)))
    return out


def parse_coverage_dir(directory: Path) -> list[FileCov]:
    """`<directory>/<suite>/summary.json` (+ coverage.lcov)를 스위트별로 읽는다."""
    result: list[FileCov] = []
    if not directory.is_dir():
        return result
    for sdir in sorted(p for p in directory.iterdir() if p.is_dir()):
        summ = sdir / "summary.json"
        if not summ.exists():
            continue
        lcov = parse_lcov(sdir / "coverage.lcov") if (sdir / "coverage.lcov").exists() else {}
        data = json.loads(summ.read_text(encoding="utf-8"))
        for d in data.get("data", []):
            for f in d.get("files", []):
                path = norm_path(f["filename"])
                s = f.get("summary", {})
                fc = FileCov(
                    suite=sdir.name, path=path,
                    lines=_pair(s.get("lines")), functions=_pair(s.get("functions")),
                    branches=_pair(s.get("branches")), mcdc=_pair(s.get("mcdc")),
                )
                info = lcov.get(path)
                if info:
                    fc.uncovered_lines = sorted(l for l, h in info["da"].items() if h == 0)
                    fc.funcs = _function_cov(info)
                result.append(fc)
    return result
