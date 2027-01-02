# webinar docs

> `docs/`는 GitHub Pages로 공개되는 **웨비나 허브** 웹앱입니다. 매일 수집된 `webinars.json`을 읽어 달력·목록·대시보드로 보여 주고, 구독용 `webinars.ics` 피드를 함께 제공합니다. 이 문서는 폴더 안의 페이지·스크립트·데이터가 어떻게 이어지는지 한 장으로 정리한 안내판입니다.

> [!NOTE]
> 이 README는 웹앱 본체가 아닙니다. 페이지 HTML은 `scripts/build_pages.py`가 생성하므로 HTML을 직접 고치지 말고 스크립트를 수정하세요(루트 [README](../README.md#github-pages) 기준).

---

## 한눈에 보기

| 항목 | 값 | 근거 |
|---|---|---|
| 메뉴 페이지 | **3개** (달력 · 목록 · 대시보드) + 루트 이동 페이지 1개 | `docs/*/index.html`, `docs/index.html` |
| 스크립트 | **2개** — `app.js`(화면), `site.js`(접속 게이트) | `docs/assets/` |
| 데이터 파일 | **2개** — `webinars.json`, `webinars.ics` | `docs/` |
| 갱신 워크플로 | **2개** — `daily.yml`(cron 08:00·20:00 KST), `add-webinar.yml`(수동) | `.github/workflows/` |
| 게시 방식 | Deploy from a branch: `main` / `/docs` | 루트 README "GitHub Pages" |
| 접근 제한 | 접속 코드 게이트 (해시만 저장) | `docs/config/access.json`, `site.js` |

### 데이터 스냅샷 (산출, 2027-01-02 기준)

`docs/webinars.json`을 그대로 세어 낸 구조 정보입니다. 데이터는 봇이 하루 두 번 갱신하므로 지금 값과 다를 수 있습니다.

| 항목 | 값 | 근거 |
|---|---|---|
| 레코드 수 | **120건** (`count` 필드와 일치) | `webinars.json` → `webinars[]` |
| 생성 시각 | 2027-01-02T03:56 KST | `generated_at` |
| 일정 기간 | 2026-11-05 ~ 2027-01-28 | `start_kst` 최소~최대 |
| 경품 정보가 있는 일정 | 7건 (경품 항목 14개: survey 7 · question 6 · attendance 1) | `prizes[].type` |
| 등록 완료 표시 | 5건 | `registered: true` |
| ICS 이벤트 | 20건 — 예정 일정만 내보냄 | `webinars.ics`의 `BEGIN:VEVENT`, `ics_export.export()`의 `is_upcoming` |
| `data/webinars.json`과 비교 | 동일 파일 | `daily.yml` "Republish docs" 단계가 복사 |

```mermaid
xychart-beta
    title "월별 일정 수 (산출, 2027-01-02 기준)"
    x-axis [ "2026-11", "2026-12", "2027-01" ]
    y-axis "건수" 0 --> 60
    bar [50, 50, 20]
```

```mermaid
pie showData
    title 출처별 레코드 수 (산출, 2027-01-02 기준)
    "talkit" : 25
    "e4ds" : 24
    "allshowtv" : 20
    "dubiz" : 20
    "chontv" : 12
    "zdnet" : 8
    "ddtube" : 7
    "cadgraphics" : 3
    "sharedit" : 1
```

<details><summary>레코드 필드 14개 (모든 레코드에 존재)</summary>

| 필드 | 뜻 |
|---|---|
| `id` | 출처-해시 형식 식별자 |
| `source` | 사이트 키 (루트 README "대상 사이트" 표) |
| `title` · `description` · `host` · `tags` | 일정 본문 정보 |
| `url` · `register_url` | 원문·등록 링크 |
| `start_kst` · `end_kst` | 시작·종료 (KST ISO 8601) |
| `thumbnail` · `prize_images` | 이미지 URL |
| `prizes` | `{type, item, condition}` 목록 |
| `registered` | 사전등록 완료 여부 |

</details>

---

## 페이지 맵

| 페이지 | 주소 | `<title>` / 머리 | 보여 주는 것 |
|---|---|---|---|
| 루트 | `/webinar/` | 웨비나 허브 | 즉시 `calendar/`로 이동 (meta refresh + `location.replace`) |
| 📅 달력 | `/webinar/calendar/` | 웨비나 달력 · 웨비나 허브 | 월별 달력, 이전/다음 달, 출처·경품 필터, 검색 — "달력에서 날짜를 정한 뒤 원문을 확인하세요" |
| 📋 목록 | `/webinar/list/` | 웨비나 목록 · 웨비나 허브 | 출처·경품 필터와 검색으로 좁힌 일정 목록 — "검색과 필터로 필요한 일정만 읽으세요" |
| 📊 대시보드 | `/webinar/dashboard/` | 대시보드 · 웨비나 허브 | 웨비나 통계 대시보드 — "통계의 범위를 먼저 확인하세요" |

세 메뉴 페이지 모두 같은 `assets/app.js`·`assets/site.js`를 불러오고, 일정 상세 모달과 "구글 캘린더 구독 방법" 도움말을 공유합니다.

---

## 데이터 흐름

사이트 수집부터 화면까지의 흐름입니다. 수집·등록·캘린더 단계는 루트 README와 워크플로에 적힌 그대로 옮겼습니다.

```mermaid
flowchart LR
    subgraph GA["⏰ GitHub Actions (self-hosted)"]
        D["daily.yml<br/>cron 08:00 · 20:00 KST"]
        M["add-webinar.yml<br/>수동 입력"]
    end
    P["webinar.pipeline<br/>수집·경품·병합"]
    MAN["webinar.manual<br/>config/manual_webinars.yaml"]
    DATA[("data/webinars.json")]
    J[("docs/webinars.json")]
    I[("docs/webinars.ics<br/>예정 일정만")]
    GC["Google Calendar<br/>calendar_sync"]
    subgraph WEB["🌐 docs/ (GitHub Pages)"]
        SITE["assets/site.js<br/>접속 게이트"]
        APP["assets/app.js<br/>렌더링"]
        CAL["calendar/"]
        LIST["list/"]
        DASH["dashboard/"]
    end
    ACC[("config/access.json<br/>해시만 저장")]

    D --> P --> DATA
    M --> MAN --> DATA
    DATA -- "cp" --> J
    DATA -- "ics_export" --> I
    DATA --> GC
    ACC --> SITE
    SITE --> APP
    J -- "fetch" --> APP
    APP --> CAL
    APP --> LIST
    APP --> DASH
    I -. "URL로 구독" .-> USER(["사용자 캘린더"])
```

> [!TIP]
> 수동 등록(`add-webinar.yml`)은 입력값을 `config/manual_webinars.yaml`에 기록한 뒤 `webinar.manual apply`로 데이터·ICS를 다시 만들고, 이어서 구글 캘린더까지 동기화합니다(워크플로 단계: *Record webinar and rebuild dataset* → *Commit and push* → *Sync Google Calendar*).

---

## 기능 카드

| | 기능 | 설명 | 근거 |
|---|---|---|---|
| 📅 | 월별 달력 | 달력 뷰, 이전/다음 달 이동 | `renderCalendar()` |
| 📋 | 목록 | 예정/지난 건수, 지난 웨비나 숨기기 토글 | `renderList()`, 루트 README |
| 📊 | 대시보드 | 카드 4개 — 사이트별 웨비나 수 · 기술 종목 분포(제목 키워드 자동 분류) · 월별 웨비나 추이 · 연도별 웨비나 수, 기간/사이트 칩 토글 | `renderDashboard()`, `hbars()`, `stackedVbars()` |
| 🔎 | 필터·검색 | 출처·경품 필터, 제목·주최·태그 키워드 검색 | `renderFilters()`, `matchesQuery()` |
| 🎁 | 경품 상세 | 일정 모달에서 경품 조건 표시 | `openModal()` |
| ➕ | 캘린더 추가 | 구글 캘린더 추가 링크, 1건 ICS 저장 | `gcalLink()`, `downloadWebinarIcs()` |
| 🔗 | 구독 피드 | `webinars.ics`를 URL로 구독 | 루트 README 6단계 아래 안내 |
| 🔐 | 접속 게이트 | 코드를 브라우저에서 해시해 비교, 탭 단위 기억 | `site.js` `initAuth()`·`unlock()` |

> [!WARNING]
> 접속 게이트는 정적 사이트의 **간단한 접근 제한**입니다. `access.json`에는 코드의 해시만 저장되지만, 데이터 파일(`webinars.json`, `webinars.ics`)은 클라이언트에 그대로 노출됩니다(루트 README "접근 제한").

---

## 갱신·실행 단계

```mermaid
sequenceDiagram
    autonumber
    participant CR as daily.yml
    participant PP as pipeline
    participant RG as registrar
    participant GC as calendar_sync
    participant DOC as docs/
    CR->>CR: pytest -q · runner_diag.sh
    CR->>PP: python -m webinar.pipeline -v
    PP-->>CR: data/webinars.json
    CR->>RG: 자동 등록 (enabled 사이트만)
    CR->>GC: --all --strict 동기화
    CR->>DOC: cp data/webinars.json docs/ + ics_export
    CR->>CR: coverage 요약 → commit_data.sh 커밋
```

로컬에서 확인할 때(루트 README "로컬 실행"):

1. `pip install -r requirements.txt` 후 `python -m playwright install chromium`
2. `export PYTHONPATH=src` → `pytest`
3. `python -m webinar.pipeline -v` 로 `data/`·`docs/` 생성
4. 머리글·메뉴를 바꿨다면 `python scripts/build_pages.py` (`tests/test_pages.py`가 생성 결과와 비교)
5. `python -m http.server -d docs 8000` → <http://localhost:8000> 미리보기

---

## 폴더 트리

```
docs/
├── index.html            → calendar/ 로 이동
├── calendar/index.html   달력 메뉴
├── list/index.html       목록 메뉴
├── dashboard/index.html  대시보드 메뉴
├── assets/
│   ├── app.js            달력·목록·대시보드·모달 렌더링
│   ├── site.js           접속 코드 게이트
│   └── style.css
├── config/access.json    접속 코드 해시 설정
├── webinars.json         화면이 읽는 데이터 (data/webinars.json 복사본)
├── webinars.ics          예정 일정 구독 피드
├── .nojekyll
└── README.md             이 안내판
```

## 어디서부터 읽을까

1. **사이트를 쓰기만 한다** → 위 [페이지 맵](#페이지-맵)에서 메뉴 주소를 고르세요.
2. **데이터가 언제 바뀌나 궁금하다** → [데이터 흐름](#데이터-흐름)과 `.github/workflows/daily.yml`.
3. **화면을 고치고 싶다** → `scripts/build_pages.py`(HTML)와 `docs/assets/app.js`(동작).
4. **수집이 막힌 일정을 넣고 싶다** → 루트 README "수집이 막힌 웨비나 등록" (Actions → 웨비나 수동 등록).
5. **접속 코드를 바꾸고 싶다** → 루트 README "접속 코드 변경 방법".
