"""HTML 렌더링 (표준 라이브러리만 사용). 모든 동적 값은 html.escape 로 이스케이프한다."""
from __future__ import annotations

from html import escape as e
from pathlib import Path

from .aggregate import METRICS, Results, pct
from .charts import COLORS, donut, hbars

CSS = """
:root{--bg:#f5f7fa;--card:#fff;--fg:#1f2937;--mut:#6b7280;--line:#e5e7eb;--pass:#2e9e5b;--fail:#d64545;--warn:#e0a100;--link:#2563eb}
@media(prefers-color-scheme:dark){:root{--bg:#10141a;--card:#1a2029;--fg:#e5e7eb;--mut:#9ca3af;--line:#2a3340;--link:#6ea8fe}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,"Segoe UI","Malgun Gothic",sans-serif}
a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}
header{background:var(--card);border-bottom:1px solid var(--line);padding:14px 24px;display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center}
header h1{margin:0;font-size:20px}header .meta{color:var(--mut);font-size:13px}
nav{display:flex;gap:4px;flex-wrap:wrap;margin-left:auto}nav a{padding:5px 12px;border-radius:6px;color:var(--fg)}nav a.cur{background:var(--link);color:#fff}
main{max-width:1200px;margin:0 auto;padding:20px 24px 60px}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:700;color:#fff}
.badge.pass{background:var(--pass)}.badge.fail{background:var(--fail)}.badge.warn{background:var(--warn)}.badge.na{background:#8a94a6}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:16px}
@media(max-width:600px){.grid{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
.card h2{margin:0 0 10px;font-size:16px;display:flex;align-items:center;gap:8px}
.card .body{display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.btn{display:inline-block;margin-top:12px;padding:6px 14px;border:1px solid var(--link);border-radius:6px;color:var(--link);font-weight:600}
.btn:hover{background:var(--link);color:#fff;text-decoration:none}
table{width:100%;border-collapse:collapse;font-size:13px;margin:8px 0}
th,td{padding:6px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{color:var(--mut);font-weight:600;white-space:nowrap}th.sortable{cursor:pointer}th.sortable:hover{color:var(--fg)}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.pass{color:var(--pass)}.fail{color:var(--fail)}.warn{color:var(--warn)}.mut{color:var(--mut)}
details{border:1px solid var(--line);border-radius:8px;margin:8px 0;background:var(--card)}
details>summary{cursor:pointer;padding:8px 12px;font-weight:600;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
details>.in{padding:0 12px 8px}details details{margin-left:8px}
.filter{width:100%;max-width:320px;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg);margin:6px 0}
code,pre{font-family:Consolas,monospace;font-size:12px}pre{white-space:pre-wrap;background:var(--bg);padding:8px;border-radius:6px}
h2.sec{margin:24px 0 4px;font-size:17px}.empty{padding:16px;color:var(--mut);text-align:center}
.legend span{margin-right:12px;font-size:12px;color:var(--mut)}.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px}
"""

JS = """
function vrFilter(inp){const q=inp.value.toLowerCase();
 inp.parentElement.querySelectorAll('table tbody tr').forEach(r=>{r.style.display=r.textContent.toLowerCase().includes(q)?'':'none'});
 inp.parentElement.querySelectorAll('details').forEach(d=>{if(q)d.open=true});}
function vrSort(th){const t=th.closest('table'),i=[...th.parentNode.children].indexOf(th),b=t.tBodies[0];
 const dir=th.dataset.dir==='asc'?'desc':'asc';th.dataset.dir=dir;
 const key=c=>{const v=c.dataset.v!==undefined?c.dataset.v:c.textContent.trim();const n=parseFloat(v);return isNaN(n)?v.toLowerCase():n};
 [...b.rows].sort((x,y)=>{const a=key(x.cells[i]),c=key(y.cells[i]);return(a<c?-1:a>c?1:0)*(dir==='asc'?1:-1)}).forEach(r=>b.appendChild(r));}
"""

PAGES = [("index.html", "대시보드"), ("gtest.html", "Google Test"),
         ("coverage.html", "커버리지"), ("cppcheck.html", "Cppcheck"), ("lizard.html", "Lizard")]


def badge(ok: bool | None, yes="PASS", no="FAIL") -> str:
    if ok is None:
        return '<span class="badge na">N/A</span>'
    return f'<span class="badge {"pass" if ok else "fail"}">{yes if ok else no}</span>'


def fmt_pct(p: float | None) -> str:
    return "N/A" if p is None else f"{p:.1f}%"


def cov_cell(pair: tuple[int, int]) -> str:
    p = pct(*pair)
    cls = "mut" if p is None else ("pass" if p >= 80 else "warn" if p >= 50 else "fail")
    return f'<td class="num {cls}" data-v="{-1 if p is None else p:.2f}">{fmt_pct(p)} <span class="mut">({pair[0]}/{pair[1]})</span></td>'


def table(headers: list[tuple[str, bool]], rows: list[str], filterable: bool = True) -> str:
    """headers: (이름, 숫자열 여부). rows: 완성된 <tr>…</tr> 문자열 목록."""
    if not rows:
        return '<div class="empty">데이터 없음</div>'
    th = "".join(f'<th class="sortable{" num" if n else ""}" onclick="vrSort(this)">{e(h)}</th>' for h, n in headers)
    flt = '<input class="filter" placeholder="검색…" oninput="vrFilter(this)">' if filterable else ""
    return f'<div>{flt}<table><thead><tr>{th}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def td(v, num: bool = False, cls: str = "", raw: bool = False) -> str:
    c = " ".join(x for x in (("num" if num else ""), cls) if x)
    return f'<td{f" class={chr(34)}{c}{chr(34)}" if c else ""}>{v if raw else e(str(v))}</td>'


def page(name: str, title: str, body: str, build: dict, res: Results) -> str:
    nav = "".join(f'<a href="{h}"{" class=cur" if h == name else ""}>{e(t)}</a>' for h, t in PAGES)
    meta = f'빌드 {e(build["time"])}'
    if build.get("number"):
        meta = f'#{e(build["number"])} · ' + meta
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)} - {e(res.cfg["title"])}</title><style>{CSS}</style></head><body>'
            f'<header><h1>{e(res.cfg["title"])}</h1>{badge(res.overall_pass)}'
            f'<span class="meta">{meta}</span><nav>{nav}</nav></header>'
            f'<main>{body}</main><script>{JS}</script></body></html>')


# ───────────────────────── Dashboard ─────────────────────────
def card(title: str, ok: bool | None, chart: str, summary: str, href: str) -> str:
    return (f'<section class="card"><h2>{e(title)} {badge(ok)}</h2><div class="body">{chart}'
            f'<div>{summary}</div></div><a class="btn" href="{href}">상세 결과 보기 →</a></section>')


def render_index(res: Results) -> str:
    t = res.tests
    p, f, s = t.count("passed"), t.count("failed"), t.count("skipped")
    gt_chart = donut([("Passed", p, COLORS["pass"]), ("Failed", f, COLORS["fail"]),
                      ("Skipped", s, COLORS["skip"])], f"{p}/{len(t.cases)}")
    gt_sum = f'<b>{len(t.cases)}</b> 테스트<br><span class="pass">통과 {p}</span> · <span class="fail">실패 {f}</span> · <span class="mut">건너뜀 {s}</span>'

    by_suite = res.cov_by_suite()
    all_files = res.coverage
    totals = res.cov_totals(all_files)
    cov_chart = hbars([(m.capitalize() if m != "mcdc" else "MC/DC", pct(*totals[m]), COLORS["bar"])
                       for m in METRICS])
    cov_sum = f'스위트 {len(by_suite)}개 · 파일 {len({x.path for x in all_files})}개<br>' \
              + "".join(f'<span class="mut">{e(sn)}: 라인 {fmt_pct(pct(*res.cov_totals(fs)["lines"]))}</span><br>'
                        for sn, fs in by_suite.items())

    sev = res.cppcheck_by_severity()
    cc_chart = (hbars([(k, v, COLORS["fail"] if k == "error" else COLORS["warn"]) for k, v in sorted(sev.items())],
                      maximum=max(sev.values()), unit="") if sev
                else '<div class="pass" style="font-size:28px">✔</div>')
    cc_sum = f'위반 <b>{len(res.cppcheck)}</b>건' + (f'<br><span class="fail">차단 대상 {len(res.cppcheck_blocking())}건</span>' if res.cppcheck_blocking() else "")

    lim = res.cfg["lizard"]
    viol = res.lizard_violations()
    n_ccn = sum(1 for v in viol if v.ccn > lim["max_ccn"])
    n_loc = sum(1 for v in viol if v.nloc > lim["max_nloc"])
    lz_chart = donut([("정상", len(res.lizard_funcs) - len(viol), COLORS["pass"]),
                      ("위반", len(viol), COLORS["fail"])], f"{len(viol)}")
    lz_sum = (f'전체 함수 <b>{len(res.lizard_funcs)}</b>개<br>CCN &gt; {lim["max_ccn"]}: <b>{n_ccn}</b>'
              f'<br>라인 &gt; {lim["max_nloc"]}: <b>{n_loc}</b>')

    cards = (card("Google Test", res.verdict["gtest"], gt_chart, gt_sum, "gtest.html")
             + card("커버리지 (llvm-cov)", res.verdict["coverage"], cov_chart, cov_sum, "coverage.html")
             + card("Cppcheck", res.verdict["cppcheck"], cc_chart, cc_sum, "cppcheck.html")
             + card("Lizard", res.verdict["lizard"], lz_chart, lz_sum, "lizard.html"))

    cg = res.cfg["coverage"]
    rows = [
        "<tr>" + td("Google Test") + td(f"{len(t.cases)} 테스트", True) + td(f"실패 {f}, 건너뜀 {s}") + td("실패 0건") + td(badge(res.verdict["gtest"]), raw=True) + "</tr>",
        "<tr>" + td("커버리지") + td(f"라인 {fmt_pct(pct(*totals['lines']))}", True)
        + td(f"함수 {fmt_pct(pct(*totals['functions']))}, 분기 {fmt_pct(pct(*totals['branches']))}, MC/DC {fmt_pct(pct(*totals['mcdc']))}")
        + td(f"라인 ≥ {cg.get('lines')}%, 함수 ≥ {cg.get('functions')}%, 분기 ≥ {cg.get('branches')}%") + td(badge(res.verdict["coverage"]), raw=True) + "</tr>",
        "<tr>" + td("Cppcheck") + td(f"{len(res.cppcheck)} 건", True) + td(", ".join(f"{k} {v}" for k, v in sorted(sev.items())) or "-")
        + td("차단 severity 0건") + td(badge(res.verdict["cppcheck"]), raw=True) + "</tr>",
        "<tr>" + td("Lizard") + td(f"{len(viol)} 건", True) + td(f"CCN {n_ccn}, 라인 {n_loc}")
        + td(f"CCN ≤ {lim['max_ccn']}, 함수 라인 ≤ {lim['max_nloc']}") + td(badge(res.verdict["lizard"]), raw=True) + "</tr>",
    ]
    summary = table([("도구", False), ("결과", True), ("세부", False), ("기준", False), ("판정", False)], rows, filterable=False)
    return (f'<div class="grid">{cards}</div><h2 class="sec">총괄 표</h2>'
            f'<div class="card">{summary}</div>')


# ───────────────────────── Google Test ─────────────────────────
def render_gtest(res: Results) -> str:
    cases = res.tests.cases
    if not cases:
        return '<div class="empty">Google Test 결과가 없습니다.</div>'
    out = []
    suites = sorted({c.suite for c in cases})
    for sn in suites:
        sc = [c for c in cases if c.suite == sn]
        nf = sum(1 for c in sc if c.status == "failed")
        out.append(f'<h2 class="sec">스위트: {e(sn)} {badge(nf == 0)} <span class="mut">({len(sc)} 테스트, 실패 {nf})</span></h2>')
        for cls in sorted({c.cls for c in sc}):
            cc = [c for c in sc if c.cls == cls]
            cf = sum(1 for c in cc if c.status == "failed")
            rows = []
            for c in cc:
                st = {"passed": "pass", "failed": "fail", "skipped": "mut"}[c.status]
                msg = f'<pre>{e(c.message)}</pre>' if c.message else ""
                rows.append("<tr>" + td(c.name) + td(c.status.upper(), cls=st) + td(f"{c.time:.3f}s", True)
                            + td(f"{c.file}:{c.line}") + td(msg, raw=True) + "</tr>")
            tb = table([("테스트", False), ("결과", False), ("시간", True), ("위치", False), ("메시지", False)], rows, False)
            out.append(f'<details{" open" if cf else ""}><summary>{e(cls)} {badge(cf == 0)}'
                       f'<span class="mut">{len(cc)} 테스트</span></summary><div class="in">{tb}</div></details>')
    return "".join(out)


# ───────────────────────── Coverage ─────────────────────────
def render_coverage(res: Results) -> str:
    by_suite = res.cov_by_suite()
    if not by_suite:
        return '<div class="empty">커버리지 결과가 없습니다.</div>'
    labels = {"lines": "라인", "functions": "함수", "branches": "분기", "mcdc": "MC/DC"}
    out = []
    for sn, files in by_suite.items():
        tot = res.cov_totals(files)
        bad = res.cov_failed_metrics(tot)
        out.append(f'<h2 class="sec">스위트: {e(sn)} {badge(not bad)}</h2>')
        out.append('<div class="card">' + hbars([(labels[m], pct(*tot[m]), COLORS["bar"]) for m in METRICS]) + "</div>")
        for mod, mfiles in res.cov_by_module(files).items():
            mt = res.cov_totals(mfiles)
            head = f'<summary>모듈: {e(mod)} <span class="mut">라인 {fmt_pct(pct(*mt["lines"]))} · 함수 {fmt_pct(pct(*mt["functions"]))} · 분기 {fmt_pct(pct(*mt["branches"]))} · MC/DC {fmt_pct(pct(*mt["mcdc"]))}</span></summary>'
            inner = []
            for f in mfiles:
                frows = ["<tr>" + td(fn.name) + td(fn.line, True) + td(fn.hits, True, "pass" if fn.hits else "fail")
                         + cov_cell((fn.lines_covered, fn.lines_total)) + "</tr>" for fn in f.funcs]
                ftab = table([("함수", False), ("시작 라인", True), ("호출 수", True), ("라인 커버리지", True)], frows, False)
                unc = (f'<p class="warn">미실행 라인: {e(", ".join(map(str, f.uncovered_lines)))}</p>' if f.uncovered_lines else "")
                fh = (f'<summary>{e(f.path)} <span class="mut">라인 {fmt_pct(pct(*f.lines))} · 함수 {fmt_pct(pct(*f.functions))} · '
                      f'분기 {fmt_pct(pct(*f.branches))} · MC/DC {fmt_pct(pct(*f.mcdc))}</span></summary>')
                inner.append(f'<details>{fh}<div class="in">{ftab}{unc}</div></details>')
            out.append(f'<details open>{head}<div class="in">{"".join(inner)}</div></details>')
        rows = ["<tr>" + td(f.path) + td(f.module) + cov_cell(f.lines) + cov_cell(f.functions) + cov_cell(f.branches) + cov_cell(f.mcdc) + "</tr>" for f in files]
        out.append('<details><summary>파일 목록 표 (정렬/검색)</summary><div class="in">'
                   + table([("파일", False), ("모듈", False), ("라인", True), ("함수", True), ("분기", True), ("MC/DC", True)], rows)
                   + "</div></details>")
    return "".join(out)


# ───────────────────────── Cppcheck ─────────────────────────
def render_cppcheck(res: Results) -> str:
    sev = res.cppcheck_by_severity()
    head = (f'<div class="card"><b>총 {len(res.cppcheck)}건</b> '
            + " ".join(f'<span class="badge {"fail" if k == "error" else "warn"}">{e(k)} {v}</span>' for k, v in sorted(sev.items()))
            + "</div>")
    if not res.cppcheck:
        return head + '<div class="empty pass">✔ Cppcheck 위반 사항이 없습니다.</div>'
    from .model import module_of
    out = [head]
    groups: dict[str, dict[str, list]] = {}
    for i in res.cppcheck:
        groups.setdefault(module_of(i.file), {}).setdefault(i.file, []).append(i)
    for mod, files in sorted(groups.items()):
        inner = []
        for path, issues in sorted(files.items()):
            rows = ["<tr>" + td(i.severity, cls="fail" if i.severity == "error" else "warn") + td(i.id) + td(i.line, True) + td(i.msg) + "</tr>" for i in sorted(issues, key=lambda x: x.line)]
            inner.append(f'<details open><summary>{e(path)} <span class="mut">{len(issues)}건</span></summary><div class="in">'
                         + table([("Severity", False), ("ID", False), ("라인", True), ("메시지", False)], rows, False) + "</div></details>")
        n = sum(len(v) for v in files.values())
        out.append(f'<details open><summary>모듈: {e(mod)} <span class="mut">{n}건</span></summary><div class="in">{"".join(inner)}</div></details>')
    rows = ["<tr>" + td(i.severity) + td(i.id) + td(f"{i.file}:{i.line}") + td(i.msg) + "</tr>" for i in res.cppcheck]
    out.append('<details><summary>전체 목록 표 (정렬/검색)</summary><div class="in">'
               + table([("Severity", False), ("ID", False), ("위치", False), ("메시지", False)], rows) + "</div></details>")
    return "".join(out)


# ───────────────────────── Lizard ─────────────────────────
def render_lizard(res: Results) -> str:
    from .model import module_of
    lim = res.cfg["lizard"]
    viol = res.lizard_violations()
    head = (f'<div class="card">기준: CCN &gt; <b>{lim["max_ccn"]}</b> 또는 함수 라인(NCSS) &gt; <b>{lim["max_nloc"]}</b> · '
            f'전체 함수 {len(res.lizard_funcs)}개 중 위반 <b class="{"fail" if viol else "pass"}">{len(viol)}</b>개</div>')
    out = [head]
    if not viol:
        out.append('<div class="empty pass">✔ 기준을 초과하는 함수가 없습니다.</div>')
    else:
        groups: dict[str, dict[str, list]] = {}
        for v in viol:
            groups.setdefault(module_of(v.file), {}).setdefault(v.file, []).append(v)
        for mod, files in sorted(groups.items()):
            inner = []
            for path, fs in sorted(files.items()):
                rows = ["<tr>" + td(v.name) + td(v.line, True)
                        + td(v.ccn, True, "fail" if v.ccn > lim["max_ccn"] else "")
                        + td(v.nloc, True, "fail" if v.nloc > lim["max_nloc"] else "") + "</tr>" for v in fs]
                inner.append(f'<details open><summary>{e(path)}</summary><div class="in">'
                             + table([("함수", False), ("라인", True), ("CCN", True), ("함수 라인(NCSS)", True)], rows, False) + "</div></details>")
            out.append(f'<details open><summary>모듈: {e(mod)}</summary><div class="in">{"".join(inner)}</div></details>')
    # 참고용 전체 함수/파일 표
    rows = ["<tr>" + td(f.name) + td(f"{f.file}:{f.line}") + td(f.ccn, True, "fail" if f.ccn > lim["max_ccn"] else "")
            + td(f.nloc, True, "fail" if f.nloc > lim["max_nloc"] else "") + "</tr>" for f in res.lizard_funcs]
    out.append('<details><summary>전체 함수 표 (정렬/검색)</summary><div class="in">'
               + table([("함수", False), ("위치", False), ("CCN", True), ("NCSS", True)], rows) + "</div></details>")
    rows = ["<tr>" + td(f.path) + td(module_of(f.path)) + td(f.functions, True) + td(f.nloc, True) + td(f.ccn, True) + "</tr>" for f in res.lizard_files]
    out.append('<details><summary>파일 표 (정렬/검색)</summary><div class="in">'
               + table([("파일", False), ("모듈", False), ("함수 수", True), ("NCSS", True), ("CCN 합", True)], rows) + "</div></details>")
    return "".join(out)


def render_all(res: Results, build: dict, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    bodies = {"index.html": render_index(res), "gtest.html": render_gtest(res),
              "coverage.html": render_coverage(res), "cppcheck.html": render_cppcheck(res),
              "lizard.html": render_lizard(res)}
    written = []
    for name, title in PAGES:
        p = out_dir / name
        p.write_text(page(name, title, bodies[name], build, res), encoding="utf-8")
        written.append(p)
    return written
