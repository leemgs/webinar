"""A broadcast listed by both CNG TV (캐드앤그래픽스) and 토크아이티 is one entry."""
from __future__ import annotations

from webinar import pipeline, storage
from webinar.models import Webinar

T = "2026-12-20T14:00:00+09:00"


def w(source, title, start=T, **kw):
    return Webinar(source=source, title=title, url=f"https://{source}.example/{abs(hash(title)) % 999}",
                   start_kst=start, **kw)


def test_twin_is_folded_into_talkit_and_fills_its_gaps():
    cad = w("cadgraphics", "제조 AX를 이끄는 피지컬 AI와 CAE의 미래", host="인하대", description="발표자: 주승환",
            thumbnail="https://cad/t.jpg")
    tk = w("talkit", "제조 AX를 이끄는 피지컬 AI와 CAE의 미래", prize_images=["https://tk/p.jpg"])
    out = storage.merge_syndicated([cad, tk])
    assert [x.source for x in out] == ["talkit"]
    kept = out[0]
    assert kept.host == "인하대" and kept.description == "발표자: 주승환" and kept.thumbnail == "https://cad/t.jpg"
    assert kept.prize_images == ["https://tk/p.jpg"]  # what the kept record has is not overwritten


def test_kept_record_wins_over_the_dropped_ones_values():
    cad = w("cadgraphics", "AI 데이터 분석 세미나입니다", host="회사A")
    tk = w("talkit", "AI 데이터 분석 세미나입니다", host="토크 호스트")
    (kept,) = storage.merge_syndicated([cad, tk])
    assert kept.host == "토크 호스트"


def test_title_matching_ignores_spacing_punctuation_and_a_company_suffix():
    cad = w("cadgraphics", "AI 시대, 제조업 판매 채널 관리 어떻게 할까?")
    tk = w("talkit", "AI 시대 제조업 판매 채널 관리 어떻게 할까? [현대오토에버]")
    assert [x.source for x in storage.merge_syndicated([cad, tk])] == ["talkit"]


def test_different_title_or_start_or_other_sites_are_untouched():
    cad = w("cadgraphics", "CAD 전용 방송입니다 하나")
    others = [
        w("talkit", "전혀 다른 제목의 방송입니다"),                      # same start, different title
        w("talkit", "CAD 전용 방송입니다 하나", start="2026-12-20T15:00:00+09:00"),  # same title, other hour
        w("ddtube", "CAD 전용 방송입니다 하나"),                        # same title+start, not the paired site
    ]
    out = storage.merge_syndicated([cad, *others])
    assert len(out) == 4 and cad in out


def test_no_start_never_matches():
    a, b = w("cadgraphics", "시간 없는 방송입니다", start=None), w("talkit", "시간 없는 방송입니다", start=None)
    assert len(storage.merge_syndicated([a, b])) == 2


def test_twin_stays_folded_after_a_rescrape(tmp_path, monkeypatch):
    """merge() re-adds the dropped site's record from the scrape; merge_and_save() must fold it again."""
    monkeypatch.setattr(storage, "WEBINARS_JSON", tmp_path / "webinars.json")
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "WEBINARS_JSON", tmp_path / "webinars.json")
    monkeypatch.setattr(pipeline.manual, "load_manual", lambda: [])
    cad = w("cadgraphics", "반복되는 방송 제목입니다")
    tk = w("talkit", "반복되는 방송 제목입니다")
    for _ in range(2):  # two daily runs, each scraping both sites again
        merged = pipeline.merge_and_save([w("cadgraphics", "반복되는 방송 제목입니다"),
                                          w("talkit", "반복되는 방송 제목입니다")], publish=False)
        assert [x.source for x in merged] == ["talkit"]
    assert cad.id != tk.id
