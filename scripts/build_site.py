# -*- coding: utf-8 -*-
"""LOCALDATA 업종 사이트 공통 생성기 (우아미용실·우아PC방·우아동물약국). 설정은 site_cfg.py.
입력: data/stores.json.gz (process_data.py 산출: 영업/정상 업소 [id,name,type,sido,sgg,dong,addr,phone,open,extra])
출력: _site/ — 시도·시군구·동 허브(업소 목록 포함), 업종×지역 허브, (DETAIL이면) 업소 상세, 최근 개업, 안내, 검색 인덱스, sitemap(4만 단위 분할).
"""
import collections, gzip, json, os, re, shutil, sys
from datetime import datetime, timedelta, timezone

from common import *  # noqa
import site_cfg as C

sys.stdout.reconfigure(encoding="utf-8")
DATA = pathlib.Path(os.environ["DATA_DIR"]) if os.environ.get("DATA_DIR") else ROOT / "data"
TODAY = (datetime.now(timezone.utc) + timedelta(hours=9)).date()
CAP = 300          # 동 허브에 싣는 업소 수 상한
_layout0, _write0 = layout, write
_UQ = urllib.parse.unquote


def layout(path, title, desc, body, faq=None, crumbs=None, *a, **k):
    return _layout0(_UQ(path), title, desc, body, faq, [(n, _UQ(u)) for n, u in crumbs] if crumbs else crumbs, *a, **k)


def write(path, html_text, *a, **k):
    return _write0(_UQ(path), html_text, *a, **k)


ORDER = ["서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주"]


def slug(s):
    return s.replace(" ", "-")


def phone(p):
    d = re.sub(r"\D", "", p or "")
    if not d:
        return ""
    if d.startswith("02"):
        return "%s-%s-%s" % (d[:2], d[2:-4], d[-4:]) if len(d) >= 9 else d
    if len(d) in (10, 11) and d[0] == "0":
        return "%s-%s-%s" % (d[:3], d[3:-4], d[-4:])
    if len(d) == 8:
        return "%s-%s" % (d[:4], d[4:])
    return d


def load():
    rows = json.loads(gzip.open(DATA / "stores.json.gz", "rt", encoding="utf-8").read())
    ps = []
    for r in rows:
        ps.append(dict(id=r[0], name=r[1], typ=r[2], sido=r[3], sgg=r[4], dong=r[5], addr=r[6], tel=phone(r[7]), open=r[8], ex=r[9] if len(r) > 9 else {}))
    return ps


def row_html(p, detail):
    nm = ('<a href="/shop/%s/">%s</a>' % (p["id"], esc(p["name"]))) if detail else "<b>%s</b>" % esc(p["name"])
    return "<tr><td>%s</td>%s<td>%s</td><td>%s</td></tr>" % (nm, ("<td>%s</td>" % esc(p["typ"])) if C.TYPES else "", esc(p["addr"]), esc(p["tel"] or "-"))


def table(L, detail, cap=CAP):
    head = "<tr><th>%s</th>%s<th>주소</th><th>전화</th></tr>" % (C.NOUN + " 이름", "<th>종류</th>" if C.TYPES else "")
    return '<div class="tbl-wrap"><table class="tbl">%s%s</table></div>' % (head, "".join(row_html(p, detail) for p in L[:cap]))


def stats(L):
    s = "%s <b>%s곳</b>이 영업 중으로 등록돼 있습니다." % (C.NOUN, "{:,}".format(len(L)))
    if C.TYPES:
        tc = collections.Counter(p["typ"] for p in L if p["typ"])
        if tc:
            s += " " + ", ".join("%s %s곳" % (k, "{:,}".format(v)) for k, v in tc.most_common(4)) + " 순입니다."
    yrs = [int(p["open"][:4]) for p in L if p["open"][:4].isdigit()]
    if yrs:
        s += " 가장 오래된 인허가는 %d년, 최근 1년 안에 인허가를 받은 곳은 %d곳입니다." % (min(yrs), sum(1 for p in L if p["open"] >= str(TODAY - timedelta(days=365))))
    return '<p class="lead">%s</p>' % s


def hub(path, h1, sub, L, extra="", title=None, desc=None, crumbs=None, prio="0.7", faq=None, listing=True):
    L = sorted(L, key=lambda p: (p["dong"], p["name"]))
    body = ['<div class="page-head"><h1>%s</h1><p>%s</p></div>' % (esc(h1), esc(sub)), stats(L), ad(), extra]
    if listing:
        body.append('<h2 class="group-title">%s 목록</h2>%s' % (C.NOUN, table(L, C.DETAIL)))
        if len(L) > CAP:
            body.append('<p class="note">%s이 많아 %d곳만 표시했습니다. 종류나 더 작은 지역 페이지에서 좁혀 보세요.</p>' % (C.NOUN, CAP))
    write(path, layout(path, title or h1, desc or sub, "\n".join(b for b in body if b), faq, crumbs or [("홈", "/")], coupang=True), prio)


def chip(href, label, n=None):
    return '<a class="chip" href="%s">%s%s</a>' % (href, esc(label), (" <small>%s</small>" % "{:,}".format(n)) if n is not None else "")


def build():
    ps = load()
    print(C.BRAND, "업소", len(ps))
    OUT.mkdir(parents=True, exist_ok=True)
    for ch in OUT.iterdir():
        shutil.rmtree(ch) if ch.is_dir() else ch.unlink()
    by_s, by_sg, by_d, by_t, by_ts, by_tsg, by_td = (collections.defaultdict(list) for _ in range(7))
    for p in ps:
        by_s[p["sido"]].append(p)
        by_sg[(p["sido"], p["sgg"])].append(p)
        by_d[(p["sido"], p["sgg"], p["dong"])].append(p)
        if p["typ"]:
            by_t[p["typ"]].append(p)
            by_ts[(p["typ"], p["sido"])].append(p)
            by_tsg[(p["typ"], p["sido"], p["sgg"])].append(p)
            by_td[(p["typ"], p["sido"], p["sgg"], p["dong"])].append(p)
    N = C.NOUN
    # 업소 상세
    if C.DETAIL:
        dupc = collections.Counter((p["name"], p["sgg"], p["dong"]) for p in ps)
        dupc2 = collections.Counter()
        for p in ps:
            tail = " ".join([t for t in p["addr"].replace(",", " ").split() if t not in p["sido"] and t != p["sgg"].split()[0]][:3])
            p["label"] = p["name"] if dupc[(p["name"], p["sgg"], p["dong"])] == 1 else "%s (%s)" % (p["name"], tail)
            dupc2[(p["label"], p["sgg"], p["dong"])] += 1
        seen_l = collections.Counter()
        for p in ps:
            if dupc2[(p["label"], p["sgg"], p["dong"])] > 1:
                seen_l[(p["label"], p["sgg"], p["dong"])] += 1
                p["label"] += " #%d" % seen_l[(p["label"], p["sgg"], p["dong"])]
        for p in ps:
            addr_full = "%s %s %s" % (p["sido"], p["sgg"], p["dong"])
            rows = [("업종", p["typ"] or N), ("주소", p["addr"]), ("전화", p["tel"]), ("인허가일", p["open"])] + [(k, v) for k, v in p["ex"].items() if v]
            tbl = '<div class="tbl-wrap"><table class="tbl">%s</table></div>' % "".join("<tr><th>%s</th><td>%s</td></tr>" % (a, esc(b)) for a, b in rows if b)
            sib = [o for o in by_d[(p["sido"], p["sgg"], p["dong"])] if o is not p][:8]
            body = ['<div class="page-head"><h1>%s</h1><p>%s</p></div>' % (esc(p["name"]), esc(addr_full + " " + N)),
                    '<p class="lead"><b>%s</b>은(는) %s에 있는 %s입니다. 주소는 %s, 전화번호는 %s로 등록돼 있고 인허가는 %s에 받았습니다.</p>' % (esc(p["name"]), esc(addr_full), esc(p["typ"] or N), esc(p["addr"]), esc(p["tel"] or "미등록"), esc(p["open"] or "-")),
                    ad(), tbl, '<p><a class="btn" href="https://map.kakao.com/?q=%s">🗺️ 지도에서 위치 보기</a></p>' % urllib.parse.quote(p["addr"] or p["name"])]
            if sib:
                body.append('<h2 class="group-title">같은 동네 다른 %s <small>%s</small></h2>%s' % (N, esc(p["dong"]), table(sib, True, 8)))
            body.append('<div class="chips">%s%s</div>' % (chip("/region/%s/%s/%s/" % (q(p["sido"]), q(slug(p["sgg"])), q(p["dong"])), "%s %s" % (p["dong"], N)), chip("/region/%s/%s/" % (q(p["sido"]), q(slug(p["sgg"]))), "%s %s" % (p["sgg"], N))))
            body.append('<div class="note-box">%s</div>' % C.NOTE)
            faq = [("%s의 전화번호와 주소는 어떻게 되나요?" % p["name"], "공공데이터에 등록된 주소는 %s, 전화번호는 %s입니다. 이전·휴업 등으로 달라졌을 수 있어 방문 전 전화로 확인하세요." % (p["addr"], p["tel"] or "미등록"))]
            path = "/shop/%s/" % p["id"]
            ld = [{"@context": "https://schema.org", "@type": C.LD_TYPE, "name": p["name"], "address": p["addr"]}]
            if p["tel"]:
                ld[0]["telephone"] = p["tel"]
            write(path, layout(path, "%s 전화번호·주소 - %s %s" % (p["label"], p["sgg"], p["dong"]), "%s(%s %s %s) 주소와 전화번호, 인허가일. 같은 동네 %s도 함께 확인하세요." % (p["name"], p["sido"], p["sgg"], p["dong"], N), "\n".join(body), faq,
                               [("홈", "/"), (p["sido"], "/region/%s/" % q(p["sido"])), (p["sgg"], "/region/%s/%s/" % (q(p["sido"]), q(slug(p["sgg"])))), (p["name"][:24], path)], "article", ld, coupang=True), "0.4")
    # 동 허브 (+ 종류별)
    for (s, g, d), L in by_d.items():
        extra = ""
        if C.TYPES:
            tc = collections.Counter(p["typ"] for p in L if p["typ"])
            extra = '<h2 class="group-title">종류별</h2><div class="chips">%s</div>' % "".join(
                chip("/region/%s/%s/%s/%s/" % (q(s), q(slug(g)), q(d), q(t)), t, n) if n >= 5 and len(L) > n else '<span class="chip">%s <small>%d</small></span>' % (esc(t), n) for t, n in tc.most_common())
        near = [(dd, len(LL)) for (ss, gg, dd), LL in by_d.items() if ss == s and gg == g and dd != d]
        faq = [("%s %s에는 %s이 몇 곳 있나요?" % (g, d, N), "공공데이터 기준 %s %s에 영업 중으로 등록된 %s은 %s곳입니다." % (g, d, N, "{:,}".format(len(L))))]
        hub("/region/%s/%s/%s/" % (q(s), q(slug(g)), q(d)), "%s %s %s %s곳 - 주소·전화번호" % (g, d, N, "{:,}".format(len(L))), "%s %s의 %s 목록" % (s, g, C.NOUN_LIST), L, extra, "%s %s %s 추천 %s곳 - 주소·전화번호" % (g, d, N, "{:,}".format(len(L))),
            "%s %s %s %s곳의 이름·주소·전화번호를 한눈에 정리했습니다. 인허가일과 종류도 확인하세요." % (g, d, N, "{:,}".format(len(L))), [("홈", "/"), (s, "/region/%s/" % q(s)), (g, "/region/%s/%s/" % (q(s), q(slug(g)))), (d, "/region/%s/%s/%s/" % (q(s), q(slug(g)), q(d)))], "0.6", faq)
        if C.TYPES:
            for t, n in collections.Counter(p["typ"] for p in L if p["typ"]).items():
                if n >= 5 and len(L) > n:
                    L2 = by_td[(t, s, g, d)]
                    hub("/region/%s/%s/%s/%s/" % (q(s), q(slug(g)), q(d), q(t)), "%s %s %s %s곳" % (g, d, t, "{:,}".format(len(L2))), "%s %s의 %s 목록" % (s, g, t), L2, "", "%s %s %s %s곳 - 주소·전화번호" % (g, d, t, "{:,}".format(len(L2))),
                        "%s %s의 %s %s곳 이름·주소·전화번호 목록입니다." % (g, d, t, "{:,}".format(len(L2))), [("홈", "/"), (g, "/region/%s/%s/" % (q(s), q(slug(g)))), (d, "/region/%s/%s/%s/" % (q(s), q(slug(g)), q(d))), (t, "/region/%s/%s/%s/%s/" % (q(s), q(slug(g)), q(d), q(t)))], "0.5")
    # 시군구
    for (s, g), L in by_sg.items():
        dc = collections.Counter(p["dong"] for p in L)
        extra = '<h2 class="group-title">동·읍·면별</h2><div class="chips">%s</div>' % "".join(chip("/region/%s/%s/%s/" % (q(s), q(slug(g)), q(d)), d, n) for d, n in dc.most_common(150))
        if C.TYPES:
            extra += '<h2 class="group-title">종류별</h2><div class="chips">%s</div>' % "".join((chip("/type/%s/%s/%s/" % (q(t), q(s), q(slug(g))), t, n) if len(by_tsg[(t, s, g)]) >= 3 else '<span class="chip">%s <small>%d</small></span>' % (esc(t), n)) for t, n in collections.Counter(p["typ"] for p in L if p["typ"]).most_common())
        hub("/region/%s/%s/" % (q(s), q(slug(g))), "%s %s %s %s곳" % (s, g, N, "{:,}".format(len(L))), "동네별 %s 목록과 종류별 현황" % N, L, extra, "%s %s %s %s곳 - 동네별 주소·전화번호" % (s, g, N, "{:,}".format(len(L))),
            "%s %s의 %s %s곳을 동·읍·면별로 정리했습니다. 주소와 전화번호, 종류별 현황을 확인하세요." % (s, g, N, "{:,}".format(len(L))), [("홈", "/"), (s, "/region/%s/" % q(s)), (g, "/region/%s/%s/" % (q(s), q(slug(g))))], "0.7",
            [("%s %s에는 %s이 몇 곳 있나요?" % (s, g, N), "공공데이터 기준 영업 중으로 등록된 %s은 %s곳입니다." % (N, "{:,}".format(len(L))))], listing=False)
    # 시도
    for s, L in by_s.items():
        gc = collections.Counter(p["sgg"] for p in L)
        extra = '<h2 class="group-title">시군구별</h2><div class="chips">%s</div>' % "".join(chip("/region/%s/%s/" % (q(s), q(slug(g))), g, n) for g, n in gc.most_common())
        if C.TYPES:
            extra += '<h2 class="group-title">종류별</h2><div class="chips">%s</div>' % "".join(chip("/type/%s/%s/" % (q(t), q(s)), t, n) for t, n in collections.Counter(p["typ"] for p in L if p["typ"]).most_common())
        hub("/region/%s/" % q(s), "%s %s %s곳" % (s, N, "{:,}".format(len(L))), "시군구별 %s 현황" % N, L, extra, "%s %s %s곳 - 시군구별 현황" % (s, N, "{:,}".format(len(L))), "%s의 %s %s곳을 시군구별로 정리했습니다." % (s, N, "{:,}".format(len(L))),
            [("홈", "/"), ("지역별", "/region/"), (s, "/region/%s/" % q(s))], "0.8", listing=False)
    ss = [s for s in ORDER if s in by_s]
    write("/region/", layout("/region/", "지역별 %s" % N, "시도별 %s 현황" % N, '<div class="page-head"><h1>지역별 %s</h1></div>' % N + ad() + '<div class="card-grid">%s</div>' % "".join(
        '<a class="card" href="/region/%s/"><b>%s</b><span>%s곳</span></a>' % (q(s), esc(s), "{:,}".format(len(by_s[s]))) for s in ss), None, [("홈", "/"), ("지역별", "/region/")]), "0.8")
    # 종류별
    if C.TYPES:
        for t, L in by_t.items():
            sc = collections.Counter(p["sido"] for p in L)
            extra = '<h2 class="group-title">지역별</h2><div class="chips">%s</div>' % "".join(chip("/type/%s/%s/" % (q(t), q(s)), s, sc[s]) for s in ss if sc[s])
            hub("/type/%s/" % q(t), "%s %s곳 - 지역별" % (t, "{:,}".format(len(L))), "전국 %s 현황" % t, L, extra, "%s %s곳 - 전국 지역별 주소·전화번호" % (t, "{:,}".format(len(L))), "전국 %s %s곳을 지역별로 정리했습니다." % (t, "{:,}".format(len(L))), [("홈", "/"), ("종류별", "/type/"), (t, "/type/%s/" % q(t))], "0.8", listing=False)
        for (t, s), L in by_ts.items():
            gc = collections.Counter(p["sgg"] for p in L)
            extra = '<h2 class="group-title">시군구별</h2><div class="chips">%s</div>' % "".join((chip("/type/%s/%s/%s/" % (q(t), q(s), q(slug(g))), g, n) if n >= 3 else '<span class="chip">%s <small>%d</small></span>' % (esc(g), n)) for g, n in gc.most_common())
            hub("/type/%s/%s/" % (q(t), q(s)), "%s %s %s곳" % (s, t, "{:,}".format(len(L))), "%s 시군구별 현황" % s, L, extra, "%s %s %s곳 - 시군구별" % (s, t, "{:,}".format(len(L))), "%s의 %s %s곳을 시군구별로 정리했습니다." % (s, t, "{:,}".format(len(L))), [("홈", "/"), (t, "/type/%s/" % q(t)), (s, "/type/%s/%s/" % (q(t), q(s)))], "0.6", listing=False)
        for (t, s, g), L in by_tsg.items():
            if len(L) >= 3:
                hub("/type/%s/%s/%s/" % (q(t), q(s), q(slug(g))), "%s %s %s %s곳" % (s, g, t, "{:,}".format(len(L))), "%s %s %s 목록" % (s, g, t), L, "", "%s %s %s %s곳 - 주소·전화번호" % (s, g, t, "{:,}".format(len(L))),
                    "%s %s의 %s %s곳 이름·주소·전화번호 목록입니다." % (s, g, t, "{:,}".format(len(L))), [("홈", "/"), (t, "/type/%s/" % q(t)), (s, "/type/%s/%s/" % (q(t), q(s))), (g, "/type/%s/%s/%s/" % (q(t), q(s), q(slug(g))))], "0.5")
        write("/type/", layout("/type/", "종류별 %s" % N, "%s 종류별 현황" % N, '<div class="page-head"><h1>종류별 %s</h1></div>' % N + ad() + '<div class="card-grid">%s</div>' % "".join(
            '<a class="card" href="/type/%s/"><b>%s</b><span>%s곳</span></a>' % (q(t), esc(t), "{:,}".format(len(L))) for t, L in sorted(by_t.items(), key=lambda x: -len(x[1]))), None, [("홈", "/"), ("종류별", "/type/")]), "0.8")
    # 최근 개업
    recent = sorted(ps, key=lambda p: p["open"], reverse=True)[:CAP]
    write("/new/", layout("/new/", "최근 인허가 받은 %s" % N, "최근에 인허가를 받은 %s %d곳" % (N, CAP), '<div class="page-head"><h1>최근 인허가 받은 %s</h1><p>인허가일이 가장 최근인 %d곳</p></div>' % (N, CAP) + ad() +
          '<div class="tbl-wrap"><table class="tbl"><tr><th>%s</th><th>지역</th><th>인허가일</th></tr>%s</table></div>' % (N, "".join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (
              ('<a href="/shop/%s/">%s</a>' % (p["id"], esc(p["name"]))) if C.DETAIL else esc(p["name"]), esc("%s %s %s" % (p["sido"], p["sgg"], p["dong"])), esc(p["open"])) for p in recent)), None, [("홈", "/"), ("최근 인허가", "/new/")], coupang=True), "0.6")
    # 홈
    top = by_s
    body = ['<div class="hero"><h1>%s</h1><p>%s</p><div class="today-box"><div><small>등록 %s</small><b>%s곳</b></div><div><small>시군구</small><b>%d곳</b></div><div><small>동·읍·면</small><b>%s곳</b></div></div></div>' % (
        C.H1, C.HERO, N, "{:,}".format(len(ps)), len(by_sg), "{:,}".format(len(by_d))),
            '<div class="search-box"><input id="q" type="search" placeholder="%s" autocomplete="off"><div id="sr" class="sr-list"></div></div>' % esc(C.SEARCH_PH), ad(),
            '<h2 class="group-title">지역별</h2><div class="card-grid">%s</div>' % "".join('<a class="card" href="/region/%s/"><b>%s</b><span>%s곳</span></a>' % (q(s), esc(s), "{:,}".format(len(by_s[s]))) for s in ss)]
    if C.TYPES:
        body.insert(3, '<h2 class="group-title">종류별</h2><div class="card-grid">%s</div>' % "".join('<a class="card" href="/type/%s/"><b>%s</b><span>%s곳</span></a>' % (q(t), esc(t), "{:,}".format(len(L))) for t, L in sorted(by_t.items(), key=lambda x: -len(x[1]))))
    body.append('<p><a class="chip" href="/new/">최근 인허가 받은 %s</a></p>' % N)
    body.append('<script src="/assets/js/search.js"></script>')
    faq = [("%s 정보는 어디서 가져왔나요?" % N, C.SOURCE_FAQ), ("폐업한 곳도 나오나요?", "영업/정상으로 등록된 곳만 실었지만 폐업 신고 반영에 시차가 있어 실제와 다를 수 있습니다. 방문 전 전화로 확인하세요."), ("가격과 영업시간도 알 수 있나요?", C.NO_PRICE_FAQ)]
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": C.BRAND, "url": BASE + "/", "potentialAction": {"@type": "SearchAction", "target": BASE + "/?q={q}", "query-input": "required name=q"}}]
    write("/", layout("/", C.TITLE_HOME % "{:,}".format(len(ps)), C.DESC_HOME % "{:,}".format(len(ps)), "\n".join(body), faq, None, "website", ld), "1.0")
    # 검색 인덱스: 시군구·동 (업소 이름은 용량 때문에 제외)
    idx = [["%s %s" % (g, d), "/region/%s/%s/%s/" % (q(s), q(slug(g)), q(d)), s, "", ""] for (s, g, d) in by_d if len(by_d[(s, g, d)]) >= 1]
    (OUT / "search_index.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    pages_static()
    finish()


def pages_static():
    write("/guide/", layout("/guide/", C.GUIDE_TITLE, C.GUIDE_DESC, '<div class="page-head"><h1>%s</h1></div>' % C.GUIDE_TITLE + ad() + C.GUIDE_HTML + '<div class="note-box">%s</div>' % C.NOTE, None, [("홈", "/"), ("이용 안내", "/guide/")]), "0.4")
    write("/about/", layout("/about/", "데이터 설명", "%s가 사용하는 데이터를 설명합니다." % C.BRAND, '<div class="page-head"><h1>데이터 설명</h1></div><p class="lead">%s</p>' % C.ABOUT, None, [("홈", "/"), ("데이터 설명", "/about/")]), "0.3")
    write("/privacy/", layout("/privacy/", "개인정보처리방침", "%s 개인정보처리방침" % C.BRAND, '<div class="page-head"><h1>개인정보처리방침</h1></div><p class="lead">%s은(는) 회원가입·로그인 없이 이용하며 개인정보를 수집하지 않습니다. 사이트 개선을 위해 Google Analytics를 사용하고, 광고 게재를 위해 Google AdSense와 쿠팡 파트너스를 사용하며 이 과정에서 쿠키가 사용될 수 있습니다.</p>' % C.BRAND, None, [("홈", "/"), ("개인정보처리방침", "/privacy/")]), sitemap=False)


def finish():
    shutil.copytree(ROOT / "assets", OUT / "assets")
    for nf in ROOT.glob("naver*.html"):
        shutil.copy(nf, OUT / nf.name)
    today = TODAY.isoformat()
    chunks = [WRITTEN[i:i + 40000] for i in range(0, len(WRITTEN), 40000)]
    names = []
    for i, ch in enumerate(chunks, 1):
        fn = "sitemap-%d.xml" % i
        names.append(fn)
        urls = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>" % (BASE, q(p), today, pr) for p, pr in ch)
        (OUT / fn).write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls, encoding="utf-8")
    if len(names) == 1:
        shutil.move(str(OUT / names[0]), str(OUT / "sitemap.xml"))
    else:
        (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</sitemapindex>\n' % "".join("<sitemap><loc>%s/%s</loc><lastmod>%s</lastmod></sitemap>" % (BASE, n, today) for n in names), encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE, encoding="utf-8")
    (OUT / "CNAME").write_text("%s.wooahouse.com\n" % C.SLUG, encoding="utf-8")
    nf = layout("/404.html", "페이지를 찾을 수 없습니다", "요청한 페이지를 찾을 수 없습니다.", '<div class="page-head"><h1>페이지를 찾을 수 없습니다</h1></div><div class="chips"><a class="chip" href="/">홈으로</a><a class="chip" href="/region/">지역별</a></div>', None, None, noindex=True)
    (OUT / "404.html").write_text(nf, encoding="utf-8")
    print("페이지", len(WRITTEN), "(sitemap %d개)" % len(names))


if __name__ == "__main__":
    build()
