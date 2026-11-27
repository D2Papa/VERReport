"""파서/집계/렌더링 테스트. 합성 픽스처로 위반 케이스까지 검증한다."""
import json
from pathlib import Path

import pytest

from verreport.cli import collect, main
from verreport.config import load_config

GTEST = """<?xml version="1.0"?>
<testsuites tests="3" timestamp="2026-11-27T02:25:24.721" name="AllTests">
 <testsuite name="ClampUnit" tests="3">
  <testcase name="Ok" file="/work/test/unit/a.cpp" line="10" status="run" result="completed" time="0.01" classname="ClampUnit"/>
  <testcase name="Bad" file="/work/test/unit/a.cpp" line="20" status="run" result="completed" time="0.02" classname="ClampUnit">
    <failure message="expected 1 got 2" type=""/>
  </testcase>
  <testcase name="Skip" file="/work/test/unit/a.cpp" line="30" status="notrun" result="suppressed" time="0" classname="ClampUnit"/>
 </testsuite>
</testsuites>"""

CPPCHECK = """<?xml version="1.0"?><results version="2"><errors>
 <error id="nullPointer" severity="error" msg="Null pointer &lt;x&gt;" verbose="v"><location file="src/a/a.c" line="7"/></error>
 <error id="style1" severity="style" msg="style issue"><location file="src/b/b.c" line="3"/></error>
</errors></results>"""

LIZARD = """<?xml version="1.0"?><cppncss>
 <measure type="Function"><labels/>
  <item name="Big(...) at src/a/a.c:10"><value>1</value><value>95</value><value>4</value></item>
  <item name="Complex(...) at src/a/a.c:120"><value>2</value><value>30</value><value>12</value></item>
  <item name="Fine(...) at src/b/b.c:5"><value>3</value><value>10</value><value>2</value></item>
 </measure>
 <measure type="File"><labels/>
  <item name="src/a/a.c"><value>1</value><value>125</value><value>16</value><value>2</value></item>
 </measure></cppncss>"""

SUMMARY = {"data": [{"files": [{"filename": "/work/src/a/a.c", "summary": {
    "lines": {"count": 10, "covered": 5}, "functions": {"count": 2, "covered": 1},
    "branches": {"count": 4, "covered": 4}, "mcdc": {"count": 0, "covered": 0}}}]}]}

LCOV = """SF:/work/src/a/a.c
FN:1,First
FN:6,Second
FNDA:3,First
FNDA:0,Second
DA:1,3
DA:2,3
DA:3,3
DA:6,0
DA:7,0
end_of_record
"""


@pytest.fixture
def reports(tmp_path: Path) -> Path:
    (tmp_path / "test").mkdir()
    (tmp_path / "test" / "unit.xml").write_text(GTEST, encoding="utf-8")
    (tmp_path / "cppcheck.xml").write_text(CPPCHECK, encoding="utf-8")
    (tmp_path / "lizard.xml").write_text(LIZARD, encoding="utf-8")
    cov = tmp_path / "coverage" / "unit"
    cov.mkdir(parents=True)
    (cov / "summary.json").write_text(json.dumps(SUMMARY), encoding="utf-8")
    (cov / "coverage.lcov").write_text(LCOV, encoding="utf-8")
    return tmp_path


def test_parsers_and_verdict(reports):
    res = collect(reports, load_config(None))
    assert (res.tests.count("passed"), res.tests.count("failed"), res.tests.count("skipped")) == (1, 1, 1)
    assert res.tests.cases[1].message == "expected 1 got 2"
    assert res.cppcheck_by_severity() == {"error": 1, "style": 1}
    assert [f.name for f in res.lizard_violations()] == ["Complex(...)", "Big(...)"]
    f = res.coverage[0]
    assert f.path == "src/a/a.c" and f.module == "a" and f.lines == (5, 10)
    assert f.uncovered_lines == [6, 7]
    assert [(x.name, x.lines_covered, x.lines_total) for x in f.funcs] == [("First", 3, 3), ("Second", 0, 2)]
    assert res.verdict == {"gtest": False, "coverage": False, "cppcheck": False, "lizard": False}
    assert not res.overall_pass


def test_threshold_config_changes_verdict(reports):
    cfg = load_config(None)
    cfg["lizard"] = {"max_ccn": 20, "max_nloc": 200}
    cfg["cppcheck"]["fail_on"] = []
    res = collect(reports, cfg)
    assert res.verdict["lizard"] and res.verdict["cppcheck"]


def test_cli_generates_escaped_html(reports, tmp_path):
    out = tmp_path / "out"
    rc = main(["--reports", str(reports), "--out", str(out), "--fail-on-violation", "--build-number", "42"])
    assert rc == 1
    for name in ("index.html", "gtest.html", "coverage.html", "cppcheck.html", "lizard.html"):
        assert (out / name).exists()
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "2026-11-27 02:25:24.721" in index and "#42" in index and "상세 결과 보기" in index
    cc = (out / "cppcheck.html").read_text(encoding="utf-8")
    assert "Null pointer &lt;x&gt;" in cc and "<x>" not in cc


def test_empty_reports_dir_does_not_crash(tmp_path):
    out = tmp_path / "out"
    assert main(["--reports", str(tmp_path), "--out", str(out)]) == 0
    assert "데이터" in (out / "gtest.html").read_text(encoding="utf-8") or "없습니다" in (out / "gtest.html").read_text(encoding="utf-8")


def test_missing_reports_dir():
    assert main(["--reports", "does/not/exist"]) == 2
