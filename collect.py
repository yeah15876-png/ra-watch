"""출처(sources.json)에서 최신 글을 모아 data/items.json 을 만든다. 본문은 저장하지 않고 제목·링크·짧은 요약만 둔다."""
import json, re, html, hashlib, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

KST = timezone(timedelta(hours=9))
HDR = {"User-Agent": "Mozilla/5.0 (RA-Watch personal feed reader)"}
D = r"(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})"
KEEP = 800

def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=30).read()

def clean(s, n=220):
    s = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(s or ""))).strip()
    return s[:n] + ("…" if len(s) > n else "")

def to_date(s):
    for f in (parsedate_to_datetime, datetime.fromisoformat):
        try:
            d = f((s or "").strip())
            return (d.astimezone(KST) if d.tzinfo else d).date().isoformat()
        except Exception:
            pass
    m = re.search(D, s or "")
    return "%s-%02d-%02d" % (m[1], int(m[2]), int(m[3])) if m else None

def ymd(m): return "%s-%02d-%02d" % (m[1], int(m[2]), int(m[3]))

def find_dates(text, pub):
    """제목·요약에서 의견 마감일과 시행일을 찾는다. 못 찾으면 None (수동 입력 권장)."""
    dl = eff = None
    m = re.search(D + r"[^0-9]{0,6}까지", text)
    if m and "의견" in text: dl = ymd(m)
    m = re.search(r"의견[^0-9]{0,30}" + D, text)
    if m: dl = ymd(m)
    if not dl:  # '12월 26일까지 의견' 처럼 연도가 없는 경우
        m = re.search(r"(\d{1,2})월\s*(\d{1,2})일[^0-9]{0,4}까지", text)
        if m and "의견" in text and pub:
            y = int(pub[:4]); c = "%d-%02d-%02d" % (y, int(m[1]), int(m[2]))
            dl = c if c >= pub else "%d-%02d-%02d" % (y + 1, int(m[1]), int(m[2]))
    m = re.search(r"시행[^0-9]{0,15}" + D, text) or re.search(D + r"[^0-9]{0,6}(?:부터\s*)?시행", text)
    if m: eff = ymd(m)
    return dl, eff

def stage(t):
    tl = t.lower()
    for k, v in (("입법예고", "입법예고"), ("행정예고", "행정예고"), ("의견조회", "의견조회"), ("의견수렴", "의견조회"),
                 ("draft guidance", "의견조회"), ("proposed rule", "의견조회"), ("개정고시", "제·개정 고시"),
                 ("제정고시", "제·개정 고시"), ("고시", "고시"), ("시행", "시행"), ("가이드라인", "가이드라인"),
                 ("안내서", "가이드라인"), ("guidance", "가이드라인"), ("guideline", "가이드라인")):
        if k in tl: return v
    return ""

def parse_rss(src):
    root = ET.fromstring(fetch(src["url"]))
    out = []
    for it in root.iter():
        if it.tag.split("}")[-1] not in ("item", "entry"): continue
        g = lambda n: next((c for c in it if c.tag.split("}")[-1] == n), None)
        t = g("title"); l = g("link")
        link = (l.get("href") if l is not None and l.get("href") else (l.text if l is not None else "")) or ""
        if t is None or not link.strip(): continue
        dt = g("pubDate") or g("published") or g("updated") or g("date")
        body = g("description") or g("summary") or g("content")
        title = clean(t.text, 300); summ = clean(body.text if body is not None else "")
        pub = to_date(dt.text) if dt is not None else None
        dl, eff = find_dates(title + " " + summ, pub)
        out.append(dict(title=title, link=link.strip(), summary=summ, pub=pub, comment_deadline=dl,
                        effective_date=eff, stage=stage(title)))
    return out[:40]

def parse_fedreg(src):
    q = [("per_page", 40), ("order", "newest"), ("conditions[agencies][]", "food-and-drug-administration"),
         ("conditions[type][]", "PRORULE"), ("conditions[type][]", "RULE")]
    q += [("fields[]", f) for f in ("title", "type", "publication_date", "html_url", "abstract", "comments_close_on", "effective_on")]
    j = json.loads(fetch("https://www.federalregister.gov/api/v1/documents.json?" + urllib.parse.urlencode(q)))
    return [dict(title=r["title"], link=r["html_url"], summary=clean(r.get("abstract")), pub=r["publication_date"],
                 comment_deadline=r.get("comments_close_on"), effective_date=r.get("effective_on"),
                 stage="의견조회" if r["type"] == "Proposed Rule" else "시행") for r in j["results"]]

def iid(link): return hashlib.sha1(link.encode()).hexdigest()[:12]

def main():
    old = {}
    try: old = {i["id"]: i for i in json.load(open("data/items.json", encoding="utf-8"))["items"]}
    except Exception: pass
    items, errors = dict(old), []
    for s in json.load(open("sources.json", encoding="utf-8")):
        try:
            for r in (parse_fedreg(s) if s["kind"] == "fedreg" else parse_rss(s)):
                r.update(id=iid(r["link"]), source=s["name"], region=s["region"], cat=s["cat"])
                prev = items.get(r["id"], {})
                for k in ("comment_deadline", "effective_date"): r[k] = r[k] or prev.get(k)
                items[r["id"]] = r
        except Exception as e:
            errors.append("%s: %s" % (s["name"], e))
    for m in json.load(open("data/manual.json", encoding="utf-8")):  # 수동 입력이 자동 추출보다 우선
        m["id"] = iid(m["link"]); m["manual"] = True
        items[m["id"]] = {**items.get(m["id"], {}), **m}
    lst = sorted(items.values(), key=lambda i: i.get("pub") or "", reverse=True)[:KEEP]
    json.dump(dict(generated=datetime.now(KST).strftime("%Y-%m-%d %H:%M"), errors=errors, items=lst),
              open("data/items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(lst), "items;", len(errors), "source errors"); [print(" -", e) for e in errors]

if __name__ == "__main__": main()
