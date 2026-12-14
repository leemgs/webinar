"""Form sign-up: the registrant's own details, filled into a site's form — never committed, never logged."""
from __future__ import annotations

import logging

import pytest

from webinar import profile as profile_mod
from webinar import registrar
from webinar.models import Webinar
from webinar.profile import Profile, load_profile

YAML = 'name: "홍길동"\nemail: "hong@example.com"\nphone: "010-1111-2222"\ncompany: "회사"\ndepartment: "팀"\ntitle: "직책"\n'


@pytest.fixture(autouse=True)
def clean_env(monkeypatch, tmp_path):
    for k in ("REGISTRANT_PROFILE_YAML", "WEBINAR_PROFILE_FILE", *(f"REGISTRANT_{f.upper()}" for f in profile_mod.FIELDS)):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(profile_mod, "PROFILE_YAML", tmp_path / "none.yaml")


def test_no_source_means_no_profile():
    assert load_profile() is None


def test_secret_yaml_then_file_then_local_file_precedence(monkeypatch, tmp_path):
    local = tmp_path / "profile.yaml"
    local.write_text('name: "로컬"\n', encoding="utf-8")
    monkeypatch.setattr(profile_mod, "PROFILE_YAML", local)
    assert load_profile().name == "로컬"
    other = tmp_path / "elsewhere.yaml"
    other.write_text('name: "파일"\n', encoding="utf-8")
    monkeypatch.setenv("WEBINAR_PROFILE_FILE", str(other))
    assert load_profile().name == "파일"
    monkeypatch.setenv("REGISTRANT_PROFILE_YAML", YAML)
    assert load_profile().name == "홍길동"
    monkeypatch.setenv("REGISTRANT_PHONE", "010-9999-8888")  # a single field can be overridden
    p = load_profile()
    assert p.phone == "010-9999-8888" and p.email == "hong@example.com"


def test_values_never_appear_in_repr_or_str():
    p = Profile(name="홍길동", email="hong@example.com", phone="010-1111-2222")
    for text in (repr(p), str(p), f"{p}", f"{p!r}"):
        assert "홍길동" not in text and "hong@" not in text and "1111" not in text
    assert p.missing(["name", "zip", "address"]) == ["zip", "address"]


def test_committed_profile_has_every_field_the_enabled_form_sites_require():
    """config/profile.yaml is committed on purpose, so a daily run on the runner can sign up."""
    from pathlib import Path

    import yaml

    from webinar.config import load_sites
    root = Path(__file__).resolve().parents[1]
    data = yaml.safe_load((root / "config/profile.yaml").read_text(encoding="utf-8"))
    assert set(data) <= set(profile_mod.FIELDS)
    for key, cfg in load_sites().items():
        rc = cfg.get("register") or {}
        if rc.get("mode") == "form" and rc.get("enabled"):
            assert not [f for f in rc.get("required", []) if not data.get(f)], key
    example = (root / "config/profile.example.yaml").read_text(encoding="utf-8")
    assert "example.com" in example and "010-0000-0000" in example


def test_new_fields_are_known_to_the_profile(monkeypatch):
    monkeypatch.setenv("REGISTRANT_PROFILE_YAML", YAML + 'industry: "제조업"\ncompany_size: "5,000명 이상"\n')
    p = load_profile()
    assert p.industry == "제조업" and p.company_size == "5,000명 이상"
    assert "제조업" not in repr(p)


# --- the form flow, against a local page standing in for a site -------------------
FORM_PAGE = """<html><body>
<button id="open" onclick="document.getElementById('modal').style.display='block'">사전등록</button>
<div id="modal" style="display:none">
<form name="f">
  <input name="name"><input name="email"><input name="hp"><input name="co"><input name="dept"><input name="ttl">
  <input name="zip"><input name="addr">
  <input type="radio" name="news" value="y"><input type="radio" name="news" value="n">
  <input type="checkbox" name="must" value="y"> <input type="checkbox" name="marketing" value="y">
  <button type="button" id="go" onclick="send()">등록</button>
</form></div>
<script>
function send(){
  var f=document.f;
  if(!f.must.checked){ alert('동의는 필수 사항입니다.'); return; }
  window.__sent = {name:f.name.value, email:f.email.value, hp:f.hp.value, news:f.news.value||'', marketing:f.marketing.checked, must:f.must.checked};
  alert(window.__mode === 'dup' ? '이미 등록된 이메일입니다.' : '등록되었습니다.');
  document.getElementById('modal').style.display='none';
}
</script></body></html>"""

RC = {
    "mode": "form", "open_selector": "#open", "form_selector": "form[name=f]",
    "fields": {"name": "[name=name]", "email": "[name=email]", "phone": "[name=hp]", "company": "[name=co]",
               "department": "[name=dept]", "title": "[name=ttl]", "zip": "[name=zip]", "address": "[name=addr]"},
    "required": ["name", "email", "phone", "company", "department", "title", "zip", "address"],
    "choose": ["[name=news][value=n]"], "consents": ["[name=must]"],
    "submit_selector": "#go", "already_words": ["이미 등록"],
}
FULL = Profile(name="홍길동", email="hong@example.com", phone="010-1111-2222", company="회사",
               department="팀", title="직책", zip="12345", address="서울")
WEBINAR = Webinar(source="x", title="테스트 웨비나", url="about:blank", start_kst="2099-01-01T10:00:00+09:00")


@pytest.fixture
def page(tmp_path):
    pytest.importorskip("playwright")
    from webinar.browser import Browser
    try:
        b = Browser().__enter__()
    except Exception as e:  # pragma: no cover - no Chromium on this machine
        pytest.skip(f"no browser: {e}")
    html = tmp_path / "form.html"
    html.write_text(FORM_PAGE, encoding="utf-8")
    try:
        with b.page() as p:
            WEBINAR.url = WEBINAR.register_url = html.as_uri()
            yield p
    finally:
        b.__exit__(None, None, None)


def test_dry_run_fills_but_sends_nothing(page, caplog):
    with caplog.at_level(logging.INFO):
        assert registrar.register_form(page, {"register": RC}, WEBINAR, FULL, dry_run=True) is False
    assert "hong@" not in caplog.text and "1111" not in caplog.text and "홍길동" not in caplog.text
    assert page.evaluate("window.__sent") is None
    assert page.input_value("[name=email]") == "hong@example.com"
    assert page.is_checked("[name=must]") and page.is_checked("[name=news][value=n]")
    assert not page.is_checked("[name=marketing]")  # only the required consent is ticked


def test_submit_sends_the_details_and_only_the_required_consent(page, caplog):
    with caplog.at_level(logging.INFO):
        assert registrar.register_form(page, {"register": RC}, WEBINAR, FULL, dry_run=False) is True
    sent = page.evaluate("window.__sent")
    assert sent == {"name": "홍길동", "email": "hong@example.com", "hp": "010-1111-2222",
                    "news": "n", "marketing": False, "must": True}
    assert "홍길동" not in caplog.text and "hong@" not in caplog.text and "1111" not in caplog.text


def test_missing_required_detail_sends_nothing(page, caplog):
    partial = Profile(name="홍길동", email="hong@example.com")
    with caplog.at_level(logging.WARNING):
        assert registrar.register_form(page, {"register": RC}, WEBINAR, partial, dry_run=False) is False
    assert "zip" in caplog.text and "address" in caplog.text
    assert page.evaluate("window.__sent") is None


def test_site_alert_saying_already_registered_counts_as_registered(page):
    page.goto(WEBINAR.url)
    page.evaluate("window.__mode = 'dup'")
    # goto inside register_form reloads the page, so keep the mode through the site message instead
    rc = dict(RC, already_words=["등록되었습니다"])
    assert registrar.register_form(page, {"register": rc}, WEBINAR, FULL, dry_run=False) is True


def test_a_failure_alert_is_not_reported_as_registered(page):
    rc = dict(RC, consents=[])  # nothing ticked -> the site alerts "필수"
    assert registrar.register_form(page, {"register": rc}, WEBINAR, FULL, dry_run=False) is False


# --- react-select style drop-downs and a detail asked twice -------------------------
SELECT_PAGE = """<html><body>
<form name="f">
  <input name="em1" type="email"><input name="em2" type="text">
  <input id="react-select-7-input" type="text" onkeydown="openMenu(event,'a')"><div id="menu-a"></div>
  <input id="react-select-8-input" type="text" onkeydown="openMenu(event,'b')"><div id="menu-b"></div>
  <input type="hidden" id="out-a"><input type="hidden" id="out-b">
</form>
<script>
const OPTS = {a:['교육','제조업체','제조업'], b:['1~49명','5,000명 이상']};
function openMenu(e,k){
  if(e.key!=='ArrowDown') return;
  document.getElementById('menu-'+k).innerHTML = OPTS[k].map((t,i)=>'<div id="react-select-x-option-'+k+i+'" onclick="pick(\\''+k+'\\',this.innerText)">'+t+'</div>').join('');
}
function pick(k,t){ document.getElementById('out-'+k).value=t; document.getElementById('menu-'+k).innerHTML=''; }
</script></body></html>"""


def test_dropdowns_are_picked_by_exact_option_text_and_a_detail_can_fill_two_inputs(tmp_path):
    pytest.importorskip("playwright")
    from webinar.browser import Browser
    html = tmp_path / "select.html"
    html.write_text(SELECT_PAGE, encoding="utf-8")
    rc = {"fields": {"email": ["[name=em1]", "[name=em2]"]},
          "selects": {"industry": {"selector": "input[id^='react-select'][id$='-input']", "nth": 0},
                      "company_size": {"selector": "input[id^='react-select'][id$='-input']", "nth": 1}}}
    prof = Profile(email="hong@example.com", industry="제조업", company_size="5,000명 이상")
    try:
        b = Browser().__enter__()
    except Exception as e:  # pragma: no cover
        pytest.skip(f"no browser: {e}")
    try:
        with b.page() as page:
            page.goto(html.as_uri())
            typed = registrar.fill_form(page, rc, prof)
            assert typed == ["email", "industry", "company_size"]
            assert page.input_value("[name=em1]") == page.input_value("[name=em2]") == "hong@example.com"
            # "제조업" must not select the longer "제조업체"
            assert page.input_value("#out-a") == "제조업" and page.input_value("#out-b") == "5,000명 이상"
    finally:
        b.__exit__(None, None, None)


SWALLOW_PAGE = """<html><body><form name="g" onsubmit="event.preventDefault(); window.__sent=this.n.value; this.style.display='none';">
  <input name="n"><button type="submit" onclick="event.preventDefault()">등록하기</button></form></body></html>"""


def test_submit_form_reaches_the_site_when_the_button_click_is_swallowed(tmp_path):
    pytest.importorskip("playwright")
    from webinar.browser import Browser
    html = tmp_path / "swallow.html"
    html.write_text(SWALLOW_PAGE, encoding="utf-8")
    w = Webinar(source="x", title="t", url=html.as_uri(), start_kst="2099-01-01T10:00:00+09:00")
    base = {"form_selector": "form[name=g]", "fields": {"name": "[name=n]"}, "required": ["name"],
            "submit_selector": "form[name=g] button"}
    try:
        b = Browser().__enter__()
    except Exception as e:  # pragma: no cover
        pytest.skip(f"no browser: {e}")
    try:
        with b.page() as page:  # a plain click sends nothing, so it is not reported as registered
            assert registrar.register_form(page, {"register": base}, w, Profile(name="홍"), dry_run=False) is False
            assert page.evaluate("window.__sent") is None
        with b.page() as page:
            rc = dict(base, submit_form=True)
            assert registrar.register_form(page, {"register": rc}, w, Profile(name="홍"), dry_run=False) is True
            assert page.evaluate("window.__sent") == "홍"
    finally:
        b.__exit__(None, None, None)
