"""CADGraphics CNG TV: every broadcast on the list is found, with schedule, host and prize banner."""
from __future__ import annotations

import logging
from datetime import timedelta

from webinar import prizes
from webinar.scrapers import get_scraper
from webinar.scrapers.base import now_kst
from webinar.scrapers.cadgraphics import organisations

BASE = "https://www.cadgraphics.co.kr"
LIST = f"{BASE}/index.php?pages=tv&sub=tv01"
CFG = {"base_url": BASE, "listing_url": LIST}


def day(offset: int) -> str:
    return (now_kst() + timedelta(days=offset)).date().isoformat()


def box(num, title, presenter, when, prereg=False, thumb="../UPLOAD/cngtv/T1.jpg"):
    button = f"<button type='button' class='btn_red_xs' onclick=PreReg('x{num}')>사전등록</button>" if prereg else ""
    return f"""
<div class="list_box"><a href="#" onclick="goview('{num}','')">
  <div class="tv_img"><div class="img" style="background: url('{thumb}') no-repeat;background-size:contain;"></div>
    <div style="text-align:center">{button}</div></div>
  <div class="list_text"><div class="list_subject mt_5">{title}</div>
    <div class="list_info">발표자 : {presenter}</div>
    <div class="list_info"><span class="nowrap">행사일 : {when}</span></div>
    <div class="list_info">조회수 : 19 / 추천 : 0</div></div></a></div>"""


def lst(*boxes):
    return f'<html><body><div class="loadlist"><div>{"".join(boxes)}</div></div></body></html>'


def detail(intro, prize_block):
    return f"""<html><head><meta property="og:image" content="{BASE}/UPLOAD/editor/og.jpg"/></head><body>
<div class="view_body"><div class="bodyarea">
  <p><img src="../UPLOAD/editor/banner.jpg"/></p>
  <div><strong>소개 제목</strong></div>{intro}
  <b>발표자 소개</b><table><tr><td><img src="../UPLOAD/editor/face.png"/></td><td><strong>홍길동</strong> 발표자</td></tr></table>
  {prize_block}
  <div><b>참여 안내</b></div><ul><li>· 본 방송은 생방송으로 진행되며, 무료 방송입니다.</li>
  <li>· 캐드앤그래픽스 회원 로그인 후 생방송 참여시 포인트를 드립니다.</li></ul>
  <img src="../UPLOAD/editor/generic-notice.jpg"/>
</div></div></body></html>"""


PRIZE_IMAGE = ('<b>경품 안내</b><div><img src="../UPLOAD/editor/prize.jpg"/></div>'
               "<span>* 상기 경품은 사정에 따라 변동될 수 있습니다.</span>")


class Site:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_html(self, url, **kwargs):
        self.asked.append(url)
        return self.pages.get(url, "")


def detail_url(num):
    return f"{BASE}/newsview.php?pages=tv&sub=tv01&catecode=&num={num}"


def run(pages):
    site = Site(pages)
    items = get_scraper("cadgraphics", CFG).fetch(site)
    return items, site


def test_registered_with_the_site_registry():
    assert get_scraper("cadgraphics", CFG).key == "cadgraphics"


def test_card_schedule_host_title_and_poster():
    when = f"{day(10)} 15:00 ~ 16:00 (60분)"
    items, _ = run({LIST: lst(box(7, "AX 시대 책 쓰기", "오성호 대표(피플그로쓰컨설팅)", when, prereg=True)),
                    detail_url(7): detail("<p>소개 문단입니다.</p>", PRIZE_IMAGE)})
    (w,) = items
    assert w.source == "cadgraphics" and w.title == "AX 시대 책 쓰기"
    assert w.start_kst.startswith(f"{day(10)}T15:00") and w.end_kst.startswith(f"{day(10)}T16:00")
    assert w.start_kst.endswith("+09:00")
    assert w.url == w.register_url == detail_url(7)
    assert w.host == "피플그로쓰컨설팅"
    assert w.thumbnail == f"{BASE}/UPLOAD/cngtv/T1.jpg"


def test_detail_gives_intro_and_only_the_prize_banner():
    when = f"{day(3)} 14:00 ~ 15:30 (0분)"
    items, _ = run({LIST: lst(box(8, "시뮬레이션", "김박사(회사A), 이박사(회사B)", when)),
                    detail_url(8): detail("<p>소개 문단입니다.</p>", PRIZE_IMAGE)})
    (w,) = items
    assert w.end_kst.startswith(f"{day(3)}T15:30")  # "(0분)" is ignored, the range decides
    assert w.host == "회사A, 회사B"
    assert w.prize_images == [f"{BASE}/UPLOAD/editor/prize.jpg"]  # not the speaker photo or the notice banner
    assert "소개 문단입니다." in w.description and w.description.startswith("발표자: 김박사(회사A), 이박사(회사B)")
    # the "참여 안내" boilerplate (포인트를 드립니다 ...) must not turn into a prize
    assert "포인트" not in w.description and prizes.apply(w).prizes == []


def test_prize_text_is_kept_when_the_block_has_text():
    block = ('<b>경품 안내</b><p>질문을 남겨주신 분께 커피 쿠폰 증정</p>'
             "<span>* 상기 경품은 사정에 따라 변동될 수 있습니다.</span>")
    items, _ = run({LIST: lst(box(9, "행사", "홍(회사)", f"{day(2)} 10:00 ~ 11:00 (60분)")),
                    detail_url(9): detail("<p>소개</p>", block)})
    assert "커피 쿠폰" in items[0].description and "* 상기" not in items[0].description


def test_unreadable_detail_keeps_the_card():
    items, _ = run({LIST: lst(box(5, "상세 없음", "홍(회사)", f"{day(4)} 09:00 ~ 10:00 (60분)"))})
    assert [w.title for w in items] == ["상세 없음"] and items[0].description == "발표자: 홍(회사)"


def test_pages_are_walked_until_one_lies_before_the_window(caplog):
    old = "2020-01-01 10:00 ~ 11:00 (60분)"
    p1 = lst(*[box(100 + i, f"새 {i}", "홍(회사)", f"{day(i)} 14:00 ~ 15:00 (60분)") for i in range(1, 4)])
    p2 = lst(box(50, "창 안쪽", "홍(회사)", f"{day(-5)} 14:00 ~ 15:00 (60분)"),
             box(49, "오래됨", "홍(회사)", old))
    p3 = lst(box(10, "더 오래됨", "홍(회사)", old))
    p4 = lst(box(9, "읽으면 안 됨", "홍(회사)", f"{day(1)} 14:00 ~ 15:00 (60분)"))
    pages = {LIST: p1, f"{LIST}&no=16": p2, f"{LIST}&no=32": p3, f"{LIST}&no=48": p4}
    with caplog.at_level(logging.INFO):
        items, site = run(pages)
    titles = [w.title for w in items]
    assert "창 안쪽" in titles and "오래됨" not in titles and "더 오래됨" not in titles
    assert f"{LIST}&no=32" in site.asked and f"{LIST}&no=48" not in site.asked  # page 3 is the first fully old page
    assert "6 cards" in caplog.text and "4 broadcasts" in caplog.text


def test_repeated_or_empty_page_ends_the_walk():
    p1 = lst(box(1, "하나", "홍(회사)", f"{day(1)} 14:00 ~ 15:00 (60분)"))
    items, site = run({LIST: p1, f"{LIST}&no=16": p1, f"{LIST}&no=32": p1})
    assert len(items) == 1 and f"{LIST}&no=32" not in site.asked


def test_card_without_a_date_is_logged_not_dropped_silently(caplog):
    bad = box(3, "날짜 없음", "홍(회사)", "미정")
    with caplog.at_level(logging.WARNING):
        items, _ = run({LIST: lst(bad, box(4, "정상", "홍(회사)", f"{day(2)} 14:00 ~ 15:00 (60분)"))})
    assert [w.title for w in items] == ["정상"]
    assert "#3" in caplog.text and "행사일" in caplog.text


def test_list_failure_is_an_error_and_records_nothing(caplog):
    with caplog.at_level(logging.ERROR):
        items, _ = run({})
    assert items == [] and "did not load" in caplog.text


def test_organisations():
    assert organisations("류용효(디원 상무 / CNGTV 전문위원)") == "디원 상무 / CNGTV 전문위원"
    assert organisations("A(회사X), B(회사X), C(회사Y)") == "회사X, 회사Y"
    assert organisations("홍길동 대표") == ""
