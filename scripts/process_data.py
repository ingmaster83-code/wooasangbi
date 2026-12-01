# -*- coding: utf-8 -*-
"""LOCALDATA 업종 CSV → data/stores.json.gz (영업/정상만). 설정은 site_cfg.py (SRC_KEY, classify, extras).
입력 우선순위: 환경변수 CSV 경로 → data/raw/{SRC_KEY}.csv → ../_newdata/lcd/{SRC_KEY}.csv → file.localdata.go.kr 다운로드(Actions 접근 가능, Referer·UA 필요).
CSV는 CP949. 항목 수가 직전보다 크게 줄면(70% 미만) 중단. 사용: python scripts/process_data.py
"""
import csv, gzip, io, json, os, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
csv.field_size_limit(10 ** 8)
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_cfg as C  # noqa

SHORT = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천", "광주광역시": "광주", "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종",
         "경기도": "경기", "강원특별자치도": "강원", "강원도": "강원", "충청북도": "충북", "충청남도": "충남", "전북특별자치도": "전북", "전라북도": "전북", "전라남도": "전남",
         "경상북도": "경북", "경상남도": "경남", "제주특별자치도": "제주", "전남광주통합특별시": "전남광주"}
DONG = re.compile(r"(동|읍|면|리|가)$")


def raw_bytes(key):
    cands = [os.environ.get("CSV") if key == C.SRC_KEY else None, ROOT / "data" / "raw" / ("%s.csv" % key), ROOT.parent / "_newdata" / "lcd" / ("%s.csv" % key)]
    for p in cands:
        if p and Path(p).exists():
            return Path(p).read_bytes()
    import requests
    r = requests.get("https://file.localdata.go.kr/file/download/%s/info" % key, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://file.localdata.go.kr/file/%s/info" % key}, timeout=600)
    r.raise_for_status()
    return r.content


def region(road, jibun):
    for addr in (jibun, road):
        t = (addr or "").split()
        if len(t) < 3 or t[0] not in SHORT:
            continue
        sido = SHORT[t[0]]
        if sido == "세종":
            sgg, k = "세종시", 1
        else:
            if not re.search(r"(시|군|구)$", t[1]):
                continue
            if t[1].endswith("시") and len(t) > 2 and t[2].endswith("구"):
                sgg, k = t[1] + " " + t[2], 3
            else:
                sgg, k = t[1], 2
        dong = ""
        ms = re.findall(r"\(([^)]*)\)", road or "")
        if ms:
            for item in ms[-1].split(","):
                item = item.strip()
                if DONG.search(item) and " " not in item:
                    dong = item
                    break
        if not dong and len(t) > k and DONG.search(t[k]):
            dong = t[k]
        if dong:
            return sido, sgg, dong
    return "", "", ""


def fnum(v):
    try:
        x = float((v or "").strip())
        return x if x > 0 else 0
    except ValueError:
        return 0


def main():
    sources = getattr(C, "SOURCES", None) or [(C.SRC_KEY, "")]
    out, skipped, seen = [], 0, set()
    for si, (key, label) in enumerate(sources):
        txt = raw_bytes(key).decode("cp949", errors="replace")
        rd = csv.DictReader(io.StringIO(txt))
        for r in rd:
            if r.get("영업상태명") != "영업/정상":
                continue
            name = (r.get("사업장명") or "").strip()
            rid = (r.get("관리번호") or "").strip()
            gc = (r.get("개방자치단체코드") or "").strip()
            if rid and gc and not rid.startswith(gc):
                rid = gc + "-" + rid       # 관리번호가 지자체별로만 유일한 파일(PC방·한옥체험 등) 대응
            if len(sources) > 1:
                rid = "%d-%s" % (si, rid)   # 소스 간 충돌 방지
            if not name or not rid or rid in seen:
                continue
            road, jibun = (r.get("도로명주소") or "").strip(), (r.get("지번주소") or "").strip()
            sido, sgg, dong = region(road, jibun)
            if not sido:
                skipped += 1
                continue
            seen.add(rid)
            r["_src"] = label
            addr = road or jibun
            out.append([re.sub(r"[^0-9A-Za-z]", "", rid)[-24:] or rid, name, C.classify(r, name), sido, sgg, dong, addr, (r.get("전화번호") or "").strip(), (r.get("인허가일자") or "").strip()[:10], C.extras(r)])
    out.sort(key=lambda x: x[0])
    p = ROOT / "data" / "stores.json.gz"
    p.parent.mkdir(exist_ok=True)
    if p.exists():
        prev = len(json.loads(gzip.open(p, "rt", encoding="utf-8").read()))
        if prev > 1000 and len(out) < prev * 0.7:
            sys.exit("항목이 직전(%d)보다 크게 줄어(%d) 중단" % (prev, len(out)))
    cnt = {}
    for x in out:   # 정리한 관리번호가 겹치면 -2, -3… 을 붙여 유일하게(정렬 순서가 고정이라 갱신해도 같은 URL)
        cnt[x[0]] = cnt.get(x[0], 0) + 1
        if cnt[x[0]] > 1:
            x[0] = "%s-%d" % (x[0], cnt[x[0]])
    with gzip.GzipFile(p, "wb", compresslevel=9, mtime=0) as f:
        f.write(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    print("영업 업소", len(out), "지역 파싱 실패", skipped, "→", p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
