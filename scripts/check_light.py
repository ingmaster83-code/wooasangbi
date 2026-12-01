# -*- coding: utf-8 -*-
"""초대형 사이트용 가벼운 점검: sitemap에서 무작위 400페이지를 읽어 내부 링크 대상 폴더 존재·JSON-LD·title 유무를 본다(디렉터리 전체 순회 없음)."""
import json, os, random, re, sys, urllib.parse, glob
sys.stdout.reconfigure(encoding="utf-8")
root = sys.argv[1] if len(sys.argv) > 1 else "_site"
urls = []
for f in glob.glob(os.path.join(root, "sitemap-*.xml")) or [os.path.join(root, "sitemap.xml")]:
    urls += re.findall(r"<loc>https?://[^/]+(/[^<]*)</loc>", open(f, encoding="utf-8").read())
random.seed(3)
sample = random.sample(urls, min(400, len(urls)))
broken, nopage, badld, notitle, titles = [], 0, 0, 0, set()
for u in sample:
    p = os.path.join(root, urllib.parse.unquote(u).strip("/"), "index.html") if u != "/" else os.path.join(root, "index.html")
    if not os.path.exists(p):
        nopage += 1
        continue
    t = open(p, encoding="utf-8").read()
    m = re.search(r"<title>(.*?)</title>", t)
    if not m: notitle += 1
    for h in re.findall(r'href="(/[^"#?]*)', t):
        if h.startswith("//") or h.startswith("/assets/"): continue
        hh = urllib.parse.unquote(h)
        if hh.endswith("/") and not os.path.exists(os.path.join(root, hh.strip("/"), "index.html")) and hh != "/":
            broken.append(h)
    for ld in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try: json.loads(ld.replace("<\/", "</"))
        except Exception: badld += 1
print("sitemap URL", len(urls), "표본", len(sample), "페이지없음", nopage, "title없음", notitle, "깨진링크", len(set(broken)), list(set(broken))[:4], "JSON-LD오류", badld)
