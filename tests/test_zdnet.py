"""ZDNet IT'Sight: every event the site lists is found, with its full title."""
from __future__ import annotations

import logging

from webinar import prizes
from webinar.scrapers import get_scraper
from webinar.scrapers.zdnet import compose_title, event_link

BASE = "https://itsight.zdnet.co.kr"


# --- page builders (markup copied from the live site's templates) ---------------
def card(href, tag, title, date_text, time_text, img="/_1/img/1.jpg"):
    return f"""
  <div class="blogs mb-30">
    <div class="blogs__thumb pos-rel mb-30">
      <div class="blogs__thumb--img"><a href="{href}"><img alt="" src="{img}"/></a></div>
      <p class="blog-tag">{tag}</p>
    </div>
    <div class="blogs__content">
      <h4 class="mb-15"><a href="{href}">{title}</a></h4>
      <div class="blogs__content--meta">
        <p><i class="far fa-calendar-alt"></i>{date_text}</p>
        <p><i class="far fa-alarm-clock"></i>{time_text}</p>
      </div>
    </div>
  </div>"""


def list_card(slug, title):  # /list cards carry a title and a link, nothing else
    return (f'<div class="blogs"><div class="blogs__content"><h4><a href="/webinar/{slug}">{title}</a></h4>'
            "</div></div>")


def page(*body):
    return "<html><body>" + "".join(body) + "</body></html>"


EVENT_SECTION = """
<section id="pricing"><header><h2><i class="fa fa-gift"></i> EVENT</h2></header>
  <div class="plan"><div class="header"><h4>좋은 질문</h4></div><figure><img src="/_9/img/g1.jpg"/>
    <figcaption><p>실시간 댓글을 통해 질문을 남겨 주신 분들 중 추첨을 통해</p><h4>상품권 증정</h4></figcaption></figure></div>
</section>"""


def detail_hero(kicker, hero, sub_html, schedule, og="", extra=EVENT_SECTION):
    """IBM / Samsung style: hero-kicker + hero-title (+ subtitle span)."""
    return f"""<html><head><meta property="og:title" content="{og}"/></head><body>
<div class="container" id="top"><div class="welcome-message">
  <!--welcome-message-->
  <div class="hero-kicker">{kicker}</div>
  <h1 class="hero-title"> {hero} </h1>
  {sub_html}
  <p style="padding-top:60px;">{schedule}<span class="welcom_txtbox">본 세미나는 온라인으로 진행됩니다.</span></p>
</div></div>{extra}</body></html>"""


def detail_h2(lines_html, schedule, og="", extra=""):
    """Quantum / security style: <h2> with <br> breaks, then the schedule paragraph."""
    return f"""<html><head><meta property="og:title" content="{og}"/></head><body>
<div class="container" id="top"><div class="welcome-message">
  <h2><p>{lines_html}</p></h2>
  <p>{schedule}</p>
</div></div>{extra}</body></html>"""


def detail_conference(title_spans, schedule_line):
    return f"""<html><head><meta property="og:title" content="ACC2099"/></head><body>
<div class="container" id="top"><div class="welcome-message">
  <h2>{title_spans}</h2>
  <div class="info-box"><p><span class="info-label">일시</span> <span class="text_white"> {schedule_line}</span></p>
  <p><span class="info-label">장소</span> <span class="text_white"> 호텔 신라</span></p></div>
</div></div></body></html>"""


IBM_SUB = '<span>지능형 스토리지 <strong>IBM FlashSystem</strong>과<br/> 차세대 소프트웨어 정의 스토리지, <strong>IBM Fusion</strong></span>'
IBM_PAGE = detail_hero("AI 시대의 데이터 인프라 혁신", "자율 운영부터 가상화 워크로드까지", IBM_SUB,
                       "2099년 12월 1일(화) 14:00 ~ 15:00",
                       og="AI 시대의 데이터 인프라 혁신, 자율 운영부터 가상화 워크로드까지")
SAMSUNG_PAGE = detail_hero("삼성SDS REAL Talk, 현장에서 전하는 ‘진짜’ 이야기",
                           '<strong class="hero-accent">RX,</strong> 로봇만 준비하면 될까요?', "",
                           "2099년 11월 26일(목) 14:00 ~ 15:00", og="RX, 로봇만 준비하면 될까요?")
QUANTUM_PAGE = detail_h2("하이브리드 양자컴퓨팅,<br/> 그래서 실제로 어떻게 쓰나요?"
                         "</p><span>QuREKA에서 CPU·GPU·QPU 하이브리드 구조부터 <br/> CUDA-Q 기반 양자컴퓨팅 실행까지</span><p>",
                         "2099년 11월 19일(목) 14:00~15:00", og="하이브리드 양자컴퓨팅, 그래서 실제로 어떻게 쓰나요?")
CONF_PAGE = detail_conference('<span>The Next Growth Engine:</span><br/><span>AI Expedition 2027</span><br/>',
                              "2099.12.10(목) 09:00~17:20")
RECORDING_PAGE = "<html><body><h3>AI시대의 하이브리드 클라우드</h3><p>FREE RESOURCE</p></body></html>"


def plain_event(title, schedule, og=None):
    return detail_h2(title, schedule, og=og if og is not None else title)


class Site:
    """A fake browser serving fixed pages; remembers what was asked for."""

    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_html(self, url, **kwargs):
        self.asked.append(url)
        return self.pages.get(url, "")


def scraper():
    return get_scraper("zdnet", {"base_url": BASE, "listing_url": BASE + "/"})


def run(pages):
    site = Site(pages)
    return scraper().fetch(site), site


def urls(items):
    return sorted(w.url.removeprefix(BASE) for w in items)


# --- links -----------------------------------------------------------------------
def test_only_event_pages_count_as_event_links():
    assert event_link("webinar/SDT2611") == ("webinar", "SDT2611")
    assert event_link("/conference/ACC2026") == ("conference", "ACC2026")
    assert event_link("https://itsight.zdnet.co.kr/webinar/IBM2612?x=1") == ("webinar", "IBM2612")
    assert event_link("/webinar/ACC+2022/") == ("webinar", "ACC+2022")
    for not_event in ("/webinar/IBM2612/join", "/webinar/", "/list", "javascript:void(0);", "", None):
        assert event_link(not_event) is None


# --- no event slips through ------------------------------------------------------
def test_events_are_found_wherever_the_site_lists_them():
    home = page(
        # hero slider: links only, no card
        '<div class="slider__content"><a href="https://itsight.zdnet.co.kr/conference/ACC2099">자세히 보기</a></div>',
        '<div class="slider__content"><a href="https://itsight.zdnet.co.kr/webinar/SLD2099">등록하기</a></div>',
        card("webinar/SDT2099", "실시간 웨비나", "하이브리드 양자컴퓨팅", "2099-11-19 (목)", "14:00~15:00"),
        card("/webinar/OD2099", "온디맨드 웨비나", "녹화 영상", "2099-09-08(화)", "1시간4분"),
        card("/webinar/OLD2020", "실시간 웨비나", "아주 오래된 웨비나", "2020-09-03(목)", "14:00~15:00"),
        '<a href="/webinar/SDT2099/join">등록하기</a>',
        '<a href="https://other.example.com/webinar/EXT2099">외부 사이트</a>',
    )
    list1 = page(list_card("SDT2099", "하이브리드 양자컴퓨팅"), list_card("LST2099", "목록에만 있는 웨비나"),
                 list_card("OLD2020", "아주 오래된 웨비나"))
    items, site = run({
        BASE + "/": home,
        BASE + "/list": list1,
        BASE + "/list/2": page(list_card("OLD2019", "더 오래된 웨비나")),
        BASE + "/webinar/SLD2099": plain_event("슬라이더에만 있는 웨비나", "2099년 12월 2일(수) 10:00 ~ 11:00"),
        BASE + "/webinar/SDT2099": QUANTUM_PAGE,
        BASE + "/webinar/LST2099": plain_event("목록에만 있는 웨비나", "2099년 12월 3일(목) 15:00 ~ 16:00"),
        BASE + "/webinar/OD2099": RECORDING_PAGE,
        BASE + "/webinar/OLD2019": plain_event("더 오래된 웨비나", "2019년 1월 2일(수) 10:00 ~ 11:00"),
        BASE + "/conference/ACC2099": CONF_PAGE,
    })
    assert urls(items) == ["/conference/ACC2099", "/webinar/LST2099", "/webinar/SDT2099", "/webinar/SLD2099"]
    assert BASE + "/webinar/OD2099" not in site.asked  # a recording is never opened
    assert BASE + "/webinar/OLD2020" not in site.asked  # nor an event the card dates before the window
    assert not any("EXT2099" in u or "/join" in u for u in site.asked)
    conf = next(w for w in items if "ACC2099" in w.url)
    assert conf.tags == ["conference"]
    assert (conf.start_kst, conf.end_kst) == ("2099-12-10T09:00:00+09:00", "2099-12-10T17:20:00+09:00")


def test_list_pages_are_walked_until_a_whole_page_is_before_the_window():
    pages = {
        BASE + "/": page(card("webinar/A2099", "실시간 웨비나", "가", "2099-11-19 (목)", "14:00~15:00")),
        BASE + "/webinar/A2099": plain_event("가", "2099년 11월 19일(목) 14:00 ~ 15:00"),
        BASE + "/list": page(list_card("A2099", "가")),
        # page 2 still holds an in-window event (the list is not strictly ordered) ...
        BASE + "/list/2": page(list_card("B2099", "나"), list_card("OLD1", "옛")),
        BASE + "/webinar/B2099": plain_event("나", "2099년 11월 20일(금) 14:00 ~ 15:00"),
        BASE + "/webinar/OLD1": plain_event("옛", "2019년 1월 2일(수) 10:00 ~ 11:00"),
        # ... so page 3 is read; it is entirely old, so page 4 is not
        BASE + "/list/3": page(list_card("OLD2", "옛2"), list_card("OLD3", "옛3")),
        BASE + "/webinar/OLD2": plain_event("옛2", "2019년 2월 2일(수) 10:00 ~ 11:00"),
        BASE + "/webinar/OLD3": plain_event("옛3", "2019년 3월 2일(수) 10:00 ~ 11:00"),
        BASE + "/list/4": page(list_card("C2099", "다")),
        BASE + "/webinar/C2099": plain_event("다", "2099년 11월 21일(토) 14:00 ~ 15:00"),
    }
    items, site = run(pages)
    assert urls(items) == ["/webinar/A2099", "/webinar/B2099"]
    assert BASE + "/list/3" in site.asked and BASE + "/list/4" not in site.asked


def test_a_repeated_or_empty_list_page_ends_the_walk():
    pages = {
        BASE + "/": page(card("webinar/A2099", "실시간 웨비나", "가", "2099-11-19 (목)", "14:00~15:00")),
        BASE + "/webinar/A2099": plain_event("가", "2099년 11월 19일(목) 14:00 ~ 15:00"),
        BASE + "/list": page(list_card("A2099", "가")),
        BASE + "/list/2": page(list_card("A2099", "가")),  # the site repeats a page
    }
    items, site = run(pages)
    assert urls(items) == ["/webinar/A2099"]
    assert BASE + "/list/3" not in site.asked


def test_the_detail_page_decides_the_schedule_and_a_reschedule_is_picked_up():
    home = page(card("webinar/SDT2099", "실시간 웨비나", "하이브리드 양자컴퓨팅", "2099-11-19 (목)", "14:00~15:00"))
    moved = QUANTUM_PAGE.replace("2099년 11월 19일(목) 14:00~15:00", "2099년 11월 20일(금) 16:30~17:30")
    items, _ = run({BASE + "/": home, BASE + "/webinar/SDT2099": moved})
    assert [(w.start_kst, w.end_kst) for w in items] == [("2099-11-20T16:30:00+09:00", "2099-11-20T17:30:00+09:00")]


# --- failures are visible, never silent -------------------------------------------
def test_unreadable_detail_page_keeps_the_cards_schedule_and_warns(caplog):
    home = page(card("webinar/SDT2099", "실시간 웨비나", "하이브리드 양자컴퓨팅", "2099-11-19 (목)", "14:00~15:00"))
    with caplog.at_level(logging.WARNING, logger="webinar.scrapers.zdnet"):
        items, _ = run({BASE + "/": home})  # the detail page never loads
    assert [(w.title, w.start_kst) for w in items] == [("하이브리드 양자컴퓨팅", "2099-11-19T14:00:00+09:00")]
    assert "SDT2099" in caplog.text and "detail" in caplog.text


def test_a_home_card_without_a_schedule_on_its_page_warns(caplog):
    home = page(card("webinar/LAYOUT2099", "실시간 웨비나", "레이아웃이 바뀐 페이지", "시간 미정", ""))
    with caplog.at_level(logging.WARNING, logger="webinar.scrapers.zdnet"):
        items, _ = run({BASE + "/": home, BASE + "/webinar/LAYOUT2099": RECORDING_PAGE})
    assert items == [] and "LAYOUT2099" in caplog.text and "no schedule" in caplog.text


def test_a_home_page_that_does_not_load_records_nothing_and_says_so(caplog):
    with caplog.at_level(logging.ERROR, logger="webinar.scrapers.zdnet"):
        items, _ = run({})
    assert items == [] and "home page" in caplog.text


# --- titles ------------------------------------------------------------------------
def test_title_is_the_headline_plus_the_subtitle():
    home = page(
        card("webinar/IBM2099", "실시간 웨비나", "AI 시대의 데이터 인프라 혁신, 자율 운영부터 가상화 워크로드까지",
             "2099-12-01 (화)", "14:00~15:00"),
        card("webinar/SDS2099", "실시간 웨비나", "RX, 로봇만 준비하면 될까요?", "2099-11-26 (목)", "14:00~15:00"),
        card("webinar/QNT2099", "실시간 웨비나", "하이브리드 양자컴퓨팅, 그래서 실제로 어떻게 쓰나요?", "2099-11-19 (목)", "14:00~15:00"),
        card("conference/ACC2099", "conference", "The Next Growth Engine: AI Expedition 2027", "2099-12-10 (목)", "09:00~17:20"),
    )
    items, _ = run({
        BASE + "/": home, BASE + "/webinar/IBM2099": IBM_PAGE, BASE + "/webinar/SDS2099": SAMSUNG_PAGE,
        BASE + "/webinar/QNT2099": QUANTUM_PAGE, BASE + "/conference/ACC2099": CONF_PAGE,
    })
    titles = {w.url.rsplit("/", 1)[1]: w.title for w in items}
    assert titles["IBM2099"] == ("AI 시대의 데이터 인프라 혁신, 자율 운영부터 가상화 워크로드까지 - "
                                 "지능형 스토리지 IBM FlashSystem과 차세대 소프트웨어 정의 스토리지, IBM Fusion")
    # the kicker line (the series name) is not part of the headline: it becomes the subtitle
    assert titles["SDS2099"] == "RX, 로봇만 준비하면 될까요? - 삼성SDS REAL Talk, 현장에서 전하는 ‘진짜’ 이야기"
    assert titles["QNT2099"] == ("하이브리드 양자컴퓨팅, 그래서 실제로 어떻게 쓰나요? - "
                                 "QuREKA에서 CPU·GPU·QPU 하이브리드 구조부터 CUDA-Q 기반 양자컴퓨팅 실행까지")
    assert titles["ACC2099"] == "The Next Growth Engine: AI Expedition 2027"  # nothing extra to add


def test_title_falls_back_to_the_header_lines_when_no_headline_is_known():
    # a /list-only conference: the card title and og:title are just the slug
    pages = {BASE + "/": page(), BASE + "/list": page(list_card("ACC2099", "ACC2099")),
             BASE + "/webinar/ACC2099": CONF_PAGE}
    items, _ = run(pages)
    assert [w.title for w in items] == ["The Next Growth Engine: AI Expedition 2027"]
    assert compose_title(None, ["가", "나"]) == "가 나"
    assert compose_title("가나", ["가", "나"]) == "가나"


def test_giveaways_and_prize_images_come_from_the_event_section():
    home = page(card("webinar/IBM2099", "실시간 웨비나", "AI 시대의 데이터 인프라 혁신, 자율 운영부터 가상화 워크로드까지",
                     "2099-12-01 (화)", "14:00~15:00"))
    items, _ = run({BASE + "/": home, BASE + "/webinar/IBM2099": IBM_PAGE})
    [w] = items
    assert w.prize_images == [BASE + "/_9/img/g1.jpg"]
    prizes.apply(w)
    assert [(p.type, p.condition) for p in w.prizes] == [
        ("question", "좋은 질문 실시간 댓글을 통해 질문을 남겨 주신 분들 중 추첨을 통해 상품권 증정")]
