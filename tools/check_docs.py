#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_docs.py — 강연 패키지(docs/) 자체 점검. 표준 라이브러리만 사용.

검사 항목
  1) index.html의 다운로드 링크가 실제 파일을 가리키는가 (망가진 링크 0)
  2) 덱의 장 수가 페이지·README가 말하는 수와 같은가 (488 · 106 · 103)
  3) 전체 덱의 원문 링크 수 (978)
  4) 안쪽 앵커(#id)가 모두 존재하는가
  5) ZIP 2종이 열리고 항목이 비어 있지 않은가
  6) 바깥에서 받아 오는 것은 웹폰트뿐인가 (오프라인 발표 전제)

사용:  python tools/check_docs.py
"""
import re
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
PASS = FAIL = 0


def check(name, ok, detail=""):
    global PASS, FAIL
    PASS, FAIL = PASS + bool(ok), FAIL + (not ok)
    print(f"  {'✓' if ok else '✗'} {name}" + (f"  — {detail}" if detail else ""))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if d.get("href"):
            self.hrefs.append(d["href"])
        if d.get("id"):
            self.ids.add(d["id"])
        for a in ("name",):
            if d.get(a):
                self.ids.add(d[a])


def parse(path: Path) -> Links:
    p = Links()
    p.feed(path.read_text(encoding="utf-8"))
    return p


def main():
    print("═" * 66)
    print(" 강연 패키지 자체 점검 (chosen-joseon-lecture/docs)")
    print("═" * 66)

    index = DOCS / "index.html"
    ix = parse(index)

    # 1) 내부 링크 → 실제 파일
    internal = [h for h in ix.hrefs if not h.startswith(("http", "#", "mailto:", "data:"))]
    missing = sorted(h for h in internal if not (DOCS / h).exists())
    check(f"index.html 다운로드 링크 → 파일 존재 ({len(set(internal))}개)",
          not missing, ", ".join(missing) if missing else "")

    # 2) 덱 장 수
    expected = {
        "deck/chosen-joseon-full-deck.html": 488,
        "deck/chosen-joseon-stage-deck.html": 106,
        "deck/chosen-joseon-handout-slides.html": 103,
    }
    for rel, n in expected.items():
        f = DOCS / rel
        got = len(re.findall(r"<section\b", f.read_text(encoding="utf-8"))) if f.exists() else -1
        check(f"{Path(rel).name} 장 수", got == n, f"실측 {got} (기대 {n})")

    # 3) 전체 덱 원문 링크
    full = (DOCS / "deck/chosen-joseon-full-deck.html").read_text(encoding="utf-8")
    anchors = len(re.findall(r'<a\b[^>]*href="http', full))
    check("전체 덱 원문 링크", anchors == 978, f"실측 {anchors} (기대 978)")

    # 4) 앵커
    dangling = []
    for chain in [index] + [p for p in sorted((DOCS / "deck").glob("*.html"))]:
        p = parse(chain)
        for h in p.hrefs:
            if h.startswith("#") and len(h) > 1 and h[1:] not in p.ids:
                dangling.append(f"{chain.name}:{h}")
    check("문서 안 앵커(#id) 유효", not dangling, ", ".join(dangling[:5]))

    # 5) ZIP
    for z in sorted((DOCS / "skills").glob("*.zip")):
        try:
            zf = zipfile.ZipFile(z)
            bad = zf.testzip()
            n = len(zf.namelist())
            check(f"{z.name} 무결성", bad is None and n > 0, f"{n}개 항목")
        except Exception as ex:
            check(f"{z.name} 무결성", False, str(ex))

    # 6) 외부 의존
    hosts = set()
    for p in DOCS.rglob("*.html"):
        text = p.read_text(encoding="utf-8")
        for tag in re.findall(r'<(?:script[^>]*src|link[^>]*href)="(http[^"]+)"', text):
            hosts.add(urlparse(tag).netloc)
    check("바깥 의존은 웹폰트뿐", hosts <= {"fonts.googleapis.com", "fonts.gstatic.com"}, str(sorted(hosts)))

    print("─" * 66)
    print(f" 결과: {PASS} PASS / {FAIL} FAIL")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
