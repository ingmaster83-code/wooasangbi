# -*- coding: utf-8 -*-
"""우아상비약 사이트 설정 (공통 템플릿 _tpl_localdata 사용)"""
import re
SLUG = 'wooasangbi'
BRAND = '우아상비약'
SRC_KEY = 'over_the_counter_medicine_stores'
SOURCES = []
NOUN = '상비약 판매 편의점'
NOUN_LIST = '안전상비의약품 판매 편의점'
DETAIL = True
LD_TYPE = 'Store'
TYPES = ['CU', 'GS25', '세븐일레븐', '이마트24', '미니스톱', '기타']
H1 = '우리 동네 상비약 파는 편의점 찾기'
HERO = '안전상비의약품을 판매하는 전국 편의점을 동네별로 확인하세요'
SEARCH_PH = '동네 검색 (예: 역삼동, 해운대구 우동)'
TITLE_HOME = '상비약 파는 편의점 찾기 %s곳 - 동네별 주소·전화번호 | 우아상비약'
DESC_HOME = '안전상비의약품 판매업소로 등록된 전국 편의점 %s곳의 이름·주소·전화번호를 시군구·동별로 정리했습니다. 우리 동네 상비약 파는 편의점을 찾아보세요.'
NOTE = '이 정보는 행정안전부 인허가 데이터(공공데이터포털 LOCALDATA)에서 영업/정상으로 등록된 안전상비의약품 판매업소입니다. 폐업·이전 반영에 시차가 있고 영업시간·취급 품목은 제공되지 않으니 방문 전에 전화로 확인하세요.'
SOURCE_FAQ = '행정안전부가 공공데이터포털(LOCALDATA)에 공개한 안전상비의약품 판매업소 인허가 데이터에서 영업/정상 상태인 곳을 정리했습니다.'
NO_PRICE_FAQ = '제공되지 않습니다. 인허가 데이터에는 이름·주소·전화번호·영업면적·인허가일만 있어 가격·취급 품목·영업시간은 점포에 직접 확인하세요.'
GUIDE_TITLE = '상비약 파는 편의점 이용 안내'
GUIDE_DESC = '편의점에서 안전상비의약품을 살 때 알아둘 점을 정리했습니다.'
GUIDE_HTML = '<h2 class="group-title">1. 찾는 방법</h2><ol class="lead"><li><a href="/region/">지역별</a>에서 시도·시군구·동을 고릅니다.</li><li><a href="/type/">편의점 브랜드</a>(CU·GS25·세븐일레븐 등)로 좁힙니다.</li><li>방문 전에 전화로 영업 여부와 찾는 약이 있는지 확인하세요.</li></ol><h2 class="group-title">2. 알아둘 점</h2><ul class="lead"><li>안전상비의약품은 약국이 문을 닫은 시간에도 편의점에서 살 수 있도록 보건복지부가 지정한 일부 일반의약품(해열진통제·감기약·소화제·파스 등)입니다.</li><li>품목과 1회 구매 수량은 법령에 따라 제한되며 변경될 수 있습니다.</li><li>증상이 심하거나 오래가면 약을 반복해서 먹지 말고 약사·의사와 상담하세요.</li><li>복용 전 설명서의 용법·용량과 주의사항을 꼭 읽으세요.</li></ul>'
ABOUT = '우아상비약은 행정안전부가 공공데이터포털(LOCALDATA)에 공개한 <b>안전상비의약품 판매업소 인허가 데이터</b> 중 영업/정상 상태인 곳을 정리합니다. 점포 이름으로 편의점 브랜드를 나눴고 영업 면적이 있는 곳은 상세에 표시합니다. 영업시간·취급 품목은 제공되지 않으며 매월 새로 받아 갱신합니다.'


def classify(r, name):
    n = re.sub(r"\s+", "", name).lower()
    if re.search(r"^(씨유|cu)|^(주\)?)?씨유", n):
        return "CU"
    if re.search(r"gs25|gs\(25|지에스\(?gs\)?25|지에스25|cvs25|gs슈퍼|^gs", n):
        return "GS25"
    if re.search(r"세븐일레븐|7-?11|7-?eleven|세븐", n):
        return "세븐일레븐"
    if re.search(r"이마트24|emart24|이마트이십사|위드미", n):
        return "이마트24"
    if re.search(r"미니스톱|ministop", n):
        return "미니스톱"
    return "기타"


def extras(r):
    try:
        a = float((r.get("판매점영업면적") or "").strip())
    except ValueError:
        a = 0
    return {"영업 면적": "%g㎡" % round(a, 1)} if a > 0 else {}
