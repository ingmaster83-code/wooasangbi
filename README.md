# 우아상비약 (wooasangbi)

행정안전부 LOCALDATA `over_the_counter_medicine_stores` 영업/정상 업소로 만든 동네 허브 사이트(Python 정적 생성, `_tpl_localdata` 템플릿). https://wooasangbi.wooahouse.com

- `scripts/process_data.py` — CSV(CP949) → `data/stores.json.gz`. 입력은 CSV env → `data/raw` → `../_newdata/lcd` → file.localdata.go.kr 다운로드.
- `scripts/build_site.py` — 시도·시군구·동 허브(업소 목록 포함)·업종별 허브, 최근 인허가, 검색 인덱스, sitemap(4만 단위 분할).
- Actions: push·매월 3일 03:20 KST 새로 받아 빌드(커밋 없음). 네이버 토큰은 `scripts/common.py` `NAVER_TOKEN`.
