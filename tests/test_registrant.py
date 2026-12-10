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


def test_example_and_ignore_rules_keep_the_real_file_out_of_git():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    ignore = (root / ".gitignore").read_text(encoding="utf-8")
    assert "config/profile.yaml" in ignore
    example = (root / "config/profile.example.yaml").read_text(encoding="utf-8")
    assert "example.com" in example and "010-0000-0000" in example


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
