# LitHermes 사용 안내


`@litfamily/lithermes`는 npm에 공개되어 있고, 아래 명령은 최신 릴리스를 설치합니다.

[시작 페이지](../README_Ko-KR.md) · [English](./guide.md)

## 무엇인가요

LitHermes는 `@litfamily/lithermes`로 배포되는 Hermes Agent plugin입니다. planning, execution, review, evidence, handoff를 별도 mode로 나누어 작업을 안전하게 멈추고 검증된 기록으로 이어갈 수 있게 합니다.

설치는 `~/.hermes`에 이루어지며 되돌릴 수 있습니다. 설치 중 Telegram에 직접 접속하지 않고, Hermes에 없는 native team mode를 주장하지 않습니다. Gateway alias는 Hermes의 기존 dispatch surface를 사용합니다.

```mermaid
flowchart TD
    R["a request<br/>make it better"] --> DI["<b>deep-interview</b><br/>turn it into a decision-complete brief"]
    DI --> P["<b>lit-plan</b><br/>objective · non-goals<br/>action / output / <b>binary verification</b>"]
    P --> GATE{"user approves?"}
    GATE -->|no| P
    GATE -->|yes| SW["<b>start-work</b><br/>execute one slice"]

    subgraph LOOP["each slice: RED to GREEN to SURFACE to CLEAN"]
        SW --> RED["failing test first"]
        RED --> GREEN["smallest change that passes"]
        GREEN --> SURF["exercise the <b>real surface</b><br/>not just the test"]
        SURF --> CLEAN["tear down · cleanup receipt"]
    end

    CLEAN --> EV{"evidence complete?"}
    EV -->|"tests only"| SW
    EV -->|"artifact + receipt"| RW["<b>review-work</b><br/>scope · evidence · payload<br/>security · real surface"]
    RW -->|findings| SW
    RW -->|clean| HO["<b>lit-handoff</b><br/>resumable packet"]

    style GATE fill:#fff3cd,stroke:#856404
    style EV fill:#fff3cd,stroke:#856404
    style SURF fill:#d4edda,stroke:#155724
    style RW fill:#d1ecf1,stroke:#0c5460
```

> **이 흐름을 읽는 법:** plan 승인은 형식적인 단계가 아니라 각 항목에 binary verification을 붙이는 관문입니다. 한 slice는 Hermes의 실제 surface에서 evidence를 만든 뒤 임시 QA 자원을 정리해야 닫히며, 테스트 통과만으로는 handoff가 완료되지 않습니다.

## 빠른 시작

먼저 read-only 점검을 실행합니다.

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor
bunx --package @litfamily/lithermes lithermes doctor
```

plugin을 설치합니다.

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes
```

npx와 installer 승인을 모두 지정하는 첫 설치:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes
```

앞의 `--yes`는 `npx` 실행 승인이고, 뒤의 `--yes`는 Hermes config를 쓰도록 하는 LitHermes 승인입니다. npm 패키지명은 `@litfamily/lithermes`, 설치되는 binary 이름은 `lithermes`입니다.

다른 설치 방식:

```sh
bunx --package @litfamily/lithermes lithermes install --yes
npx --yes --package @litfamily/lithermes@latest -- lithermes install --dry-run
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-spinner
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes
```

`--yes` 없이 터미널에서 설치하면 질문이 카드로 나옵니다. 에이전트가 쓸 제공자와 모델, 도우미가 쓸 제공자와 모델, 그 경로를 확인하는 카드, HUD 색상, 답변 문체, 완료 벨 순서입니다. 카드마다 답이 무엇을 바꾸는지 한 문장으로 알려 주고 기본값을 표시합니다. 화살표 키나 `j`/`k`로 움직이고, 번호를 누르면 그 항목으로 건너뛰고, `Enter`로 고릅니다. 예/아니요 카드에서는 `y`나 `n`을 눌러도 됩니다. 모델 경로를 확인하기 전에는 아무것도 쓰지 않으므로, 그 전에 Ctrl+C나 Ctrl+D를 누르면 Hermes 홈은 그대로입니다. 답한 카드는 한 줄로 접히고, 마지막 카드가 설치한 것을 경고부터 보여 준 뒤 설정과 다음 할 일을 보여 줍니다. 설치가 멈추면 `INSTALL STOPPED`와 멈춘 단계, 이유를 보여 줍니다. 배지, 버튼, 선택한 줄의 끝은 터미널이 그릴 수 있으면 둥글고 아니면 네모이며, [목표 카드](#hermes---tui의-목표-카드)와 같은 규칙을 따릅니다.

`--yes`로 설치하면 `PREPARING INSTALL` 요약과 `INSTALL RECEIPT` 또는 조치 가능한 `INSTALL STOPPED` 패널을 보여줍니다. `NO_COLOR`에서는 카드가 색 없이 나옵니다. 화면 낭독기를 쓸 때처럼 번호만 묻는 plain 질문이 필요하면 `--no-spinner`를 붙이세요. dumb 터미널이나 가로 40칸, 세로 12줄보다 작은 창에서도 plain 질문이 나옵니다. redirect, CI, dry-run, `--no-spinner`에서는 plain하고 script-safe한 출력을 사용합니다.

`--yes`는 터미널에서도 아무것도 묻지 않습니다. `--style ID`나 `--hud <accent>`로 정하지 않으면 답변 문체와 HUD 색상은 그대로입니다. 설치는 [배지와 막대 끝](./install.ko.md#설치)을 둥글게 그릴 아이콘 글꼴도 없을 때 추가하고, 언제나 `ROUND_ENDS:` 줄로 끝납니다.

## 첫 사용

설치 후 Hermes CLI 또는 gateway를 재시작하고 다음처럼 입력합니다.

```text
/lit 이 폴더에 뭐가 있는지 정리해줘
/lit-loop 이 repo의 QA를 실행하고 evidence를 정리해줘
/lit-plan 이 패키지의 안전한 plan을 세워줘
```

모든 activation은 폭을 맞춘 micro LIT 마크와 `🔥 LIT IGNITED · <route> 🔥`를 표시합니다. 색상을 지원하는 터미널의 slash acknowledgement는 글자마다 주황색-분홍색-청록색을 굵게 표시합니다. xterm-256에서는 각 색상 정지점에 203, 198, 45번을 사용하며, `NO_COLOR`, CI, 비-TTY 출력에서는 일반 텍스트를 표시합니다. 자연어 route의 확인 표시는 응답 도착 시 ANSI escape 없이 들여쓴 일반 텍스트 행과 같은 라벨로 붙습니다. 모델은 다른 내용보다 먼저 첫 줄에 `🔥 **LIT IGNITED · <discipline>** 🔥`을 정확히 한 번 출력해야 하며, harness는 누락된 probe를 대신 만들지 않습니다.

```mermaid
flowchart LR
    subgraph HM["Hermes Agent"]
        PY["Python plugin host"]
    end
    subgraph LH["LitHermes payload"]
        CORE["core routing · contracts<br/>plans · runs · review"]
        GOAL["litgoal runtime"]
        LEDGER[("durable ledger")]
    end
    PY --> CORE --> LEDGER
    CORE --> GOAL --> LEDGER
    LH --> S["42 skills"]
```

> **host 연결을 한눈에 보면:** Hermes Agent가 Python plugin host를 제공하고, LitHermes의 core routing과 contract, goal/ledger runtime이 그 위에서 명령을 이어 줍니다. 설치 후 CLI 또는 gateway를 재시작하면 이 연결과 42개 skill catalog가 실제 host에 로드됩니다.

## 핵심 명령

| 명령 | 용도 |
|---|---|
| `/lit` | bounded Litwork task를 실행합니다. |
| `/lit-loop` | 명시적인 loop lifecycle을 시작하거나 확인합니다. |
| `/lit-plan` | 실행 전에 plan을 만듭니다. |
| `/review-work` | plan(`start-work` 전) 또는 완료 작업을 검토합니다. 있는 것을 보고 방식을 고르거나 `plan`·`work`로 직접 정하며, 검토 중 구현하지 않습니다. |
| `/start-work` | 승인된 plan만 실행합니다. |
| `/litgoal` | 결승선을 정하고 지킵니다. criteria, evidence, checkpoint, blocker를 관리하며 `lit-loop`와 `start-work`가 그 결승선을 향해 갑니다. |
| `lit now`, `/lit-now` | 지금 상황과 내가 할 일을 알려 줍니다. 하던 일이 있는 세션은 그 세션의 상황을, 새 세션은 최근 세션들을 여섯 줄 카드로 보여 줍니다. `lit adhd`도 같고, `/lit-adhd`와 `/lit-rewind`도 같습니다. `lit now 자세히`는 전체 보드를, `lit now --here`는 이 폴더만의 카드를 엽니다. "현재 상황은?"이나 "내가 뭐하면 돼?"처럼 질문이 메시지의 전부면 `lit` 없이도 같은 답이 나옵니다. 그 밖에는 `영어로`, `알기 쉽게`처럼 언어나 형식을 뜻하는 말만 붙일 수 있고, 다른 말이 붙으면 보통의 `lit` 작업이 됩니다. 되도록 `lit now`로 입력하세요. Hermes 설정에서 따로 허용하지 않으면 플러그인의 슬래시 명령은 답변을 시작하지 못합니다. |
| `/lit-team` | 이 세션이 이끄는 팀 모드: 맡은 조각을 `delegate_task`로 넘기고, 지켜보고, 합치고, 다시 확인해 한 번 보고합니다. 팀원은 커밋하지 않습니다. |
| `/ultra-brainstorm` | 아이디어 자식을 몇 개 띄울지 한 번 묻고 비용을 보여 준 뒤, `delegate_task`로 펼쳐 결과를 판정합니다. |
| `/lit-handoff` | live state를 확인한 continuation packet을 작성합니다. |
| `/lit-scientific-visualization` | `wjgoarxiv-skills`의 LitFamily 확장입니다. 설치되어 있지 않으면 한 번 묻고, 예라고 하면 설치합니다. |
| `/lit-humanizer` | 의미를 지키며 한국어·영어 문장을 다듬습니다. 이전 별칭: `/lit-korean`, `/text-naturalization`, `/text-neutralization`, `/korean-ai-slop-remover`. |
| `/lit_loop`, `/lit_plan` | Telegram dispatch용 gateway alias입니다. |
| `/autoconference` | 예산형 리서치 컨퍼런스: 병렬 리서처, 상호 리뷰, 합성. |
| `/autoresearch` | 예산형 실험 루프: 한 번에 한 변경, 선언한 지표로 채점. |
| `/lit-brainstorm` | 고르기 전에 아이디어 펼치기: 기법 라운드, 묶기, 점수형 쇼트리스트. |
| `/lit-comprehend` | 에이전트가 쓴 작업을 사람에게 설명: 직관, 코드 산책, 작은 예시. |
| `/lit-init` (`/init-deep`) | 낯선 저장소를 지도화해 성긴 `AGENTS.md`를 남깁니다. `/init-deep`은 옛 이름 별칭입니다. |
| `/litresearch` | 질문을 출처 너머 1차 근거까지 리서치합니다. |
| `/wikify` | 출처와 함께 발견을 작업 위키에 캡처·조회·검토합니다. |

추가로 `lit-code`, `debugging`, `lit-commit`, `lsp`, `lsp-setup`, `refactor`, `review-work`, `visual-qa` 및 관련 `lithermes:*` skill이 설치됩니다.

### 자동 핸드오프

자동 핸드오프는 기본값이 꺼짐입니다. 컨텍스트 창이 고른 퍼센트에 닿으면 모델이 핸드오프를 쓰게 하고, 압축한 뒤에 그 핸드오프를 다시 불러옵니다. 평소 쓰는 방법은 [자동 핸드오프 문서](./automatic-handoff.ko.md)에 있고, 여기서는 동작 방식을 정리합니다.

- **스위치.** `/lit-handoff auto on <percent>`(`on <percent> compact`도 되며, Hermes가 플러그인에게 압축을 시작하는 호출을 주지 않는다는 안내가 붙습니다), `auto off`, `auto status`는 모델을 부르지 않고 일반 텍스트로 답합니다. 같은 스위치를 `LITHERMES_AUTO_HANDOFF=1`과 `LITHERMES_AUTO_HANDOFF_PERCENT=<1-99>`로도 켤 수 있습니다. 환경 변수가 저장된 값보다 우선하고, 앞의 변수가 `1`이 아닌 값이면 꺼진 채로 있으며, 잘못된 퍼센트도 꺼진 채로 두고 `hermes lithermes doctor`에 경고를 띄웁니다. 내장 퍼센트는 없습니다. 숫자 없는 `on`은 마지막으로 저장한 값을 다시 쓰고, 저장한 값이 없으면 숫자를 물어봅니다. 저장된 스위치는 Hermes 홈의 `lithermes/auto-handoff.json`에 있습니다.
- **측정.** `post_api_request` 훅이 모델 호출마다 프롬프트 크기를 알려 줍니다. LitHermes는 이 값을 모델의 컨텍스트 창 크기로 나눕니다. 창 크기는 Hermes가 호출과 함께 알려 주는 값을 쓰고(상태 카드와 같은 값), 없으면 Hermes 설정의 `model.context_length`나 Hermes 자체 조회로 얻으며, 세션별 최근 측정값을 메모리에 둡니다. 도우미 에이전트는 건너뜁니다.
- **요청.** 측정값이 고른 퍼센트에 처음 닿으면 다음 `pre_llm_call`이 그 턴에 블록 하나를 붙입니다. 블록은 번들된 lit-handoff 원본을 가리키고, 파일 위쪽에 `auto-handoff-id: <id>` 줄을 넣으라고 하며, 모델이 `Handoff saved. Run /compact now.`를 알리게 합니다. (`/compact`가 없는 Hermes 0.17에서는 `/compress`입니다.) 사용량이 퍼센트 아래로 내려갔다가 다시 넘을 때만 또 나갑니다.
- **압축.** Hermes 플러그인은 압축을 시작할 수 없습니다. 사용자가 실행하거나 Hermes가 자체 기준으로 압축합니다.
- **작업 중일 때.** 세션에 start-work 실행이나 진행 중인 lit-loop 목표가 있으면, 요청은 핸드오프를 쓴 뒤 현재 행을 바로 이어 가라고 합니다. Hermes는 진행 중인 턴 안에서 압축하기 때문입니다. 사용자가 직접 압축하면(`post_compaction`의 `reason="manual"`) LitHermes가 기준을 넘을 때마다 한 번, `PluginContext.inject_message`로 `Read <handoff> and continue the current row` 턴 하나를 Hermes에 요청합니다. 기본 CLI는 이 턴을 받고, TUI·데스크톱·게이트웨이는 `plugins.entries.lithermes.allow_gateway_injection: true`가 있을 때만 받습니다. LitHermes는 이 설정을 켜지 않습니다. Hermes가 받지 않는 환경에서는 표시되는 줄과 알림이 `continue`를 입력하라고 안내하고, status와 doctor가 이유와 함께 `Resume after compaction: ...` 줄을 출력합니다.
- **다시 불러오기.** 대화 기록에 새 압축 요약이 생기면 다음 턴에 `HANDOFF.md` 또는 `.handoff/HANDOFF.md`의 요약이 붙습니다. Current State와 Next Steps 섹션을 1,400바이트 이내로, 민감한 값을 가리고 이스케이프한 읽기 전용 데이터로 넣습니다. 일반 파일이고 이 세션의 ID가 있으며 요청 뒤에 쓴 파일만 불러옵니다. 그렇지 않으면 아무것도 불러오지 않았다는 한 줄 안내만 붙습니다.
- **확인.** `hermes lithermes status`와 `doctor`가 `Automatic handoff: ...` 줄을 출력합니다. 고른 퍼센트가 Hermes 자체 압축 시점의 추정값과 같거나 높으면 doctor가 경고합니다. 추정값은 설정의 `compression` 항목과, 실행 중인 Hermes 버전의 작은 창 하한과 토큰 상한에서 나오며 근사치입니다.
- **범위.** `post_api_request`, `pre_llm_call`, 일반 텍스트로 답하는 명령만 씁니다. Hermes 0.17, 0.19, 0.21 모두 이 셋을 제공하며, 어느 것도 `inject_message`가 필요하지 않습니다. 직접 압축한 뒤의 재개 턴만 `inject_message`와 `post_compaction`을 쓰며, 이 둘이 없는 Hermes에서는 `continue`를 입력하라는 안내가 대신 나옵니다.

### Hermes Goal Tools

`lithermes_work_progress`는 child별 진행 상황을 보고합니다. 각 child는
receipt를 반환하고 parent가 merge 또는 batch completion을 추적합니다. 통합 대기는
없습니다.

전체 skill catalog는 `lit-burnoff-file`, `autoconference`, `autoresearch`,
`comment-checker`, `lit-comprehend`, `structural-search`, `browser-drive`, `debugging`,
`deep-interview`, `frontend-ui-ux`, `readme-studio`, `lit-commit`, `lit-crucible`, `lit-init`,
`lit-brainstorm`, `ultra-brainstorm`, `lit-team`, `lit-humanizer`, `lit-handoff`,
`lit-scientific-visualization`, `lit-diagram-drawer`, `lit-schematic`, `lit-pptx`, `lit-docx`, `lit-xlsx`,
`lit-hijack`, `lit-adhd`,
`lit-typographic-motion`, `lsp`, `lsp-setup`, `litresearch`, `lit-code`,
`refactor`, `lit-burnoff`, `review-work`, `rules`, `start-work`, `visual-qa`,
`wikify`, `lit-plan`, `litgoal`, `litwork`입니다.

이전 LitHermes 버전의 skill-review 상태 파일은 현재 동작에 영향을 주지 않습니다. 현재 hook은 해당 파일을 읽거나, 다시 쓰거나, 삭제하지 않으며 정리는 소유자가 별도로 결정합니다.

```mermaid
flowchart LR
    SK["a skill"] --> Q{"does it declare<br/>a capability?"}
    Q -->|"self-contained<br/>procedure"| AL["explicit allowlist entry<br/>with a written reason"]
    Q -->|"needs a corpus"| C["corpus must resolve<br/>inside the <b>packed payload</b>"]
    AL --> G1
    C --> G1["<b>payload-substance</b>"]
    G1 --> G2["<b>cross-product parity</b><br/>one product cannot ship a stub<br/>where the family ships substance"]
    G2 --> G3["<b>referenced-path resolution</b><br/>every path in a SKILL.md<br/>must exist in the tarball"]
    G3 --> OK["installs and works<br/>on a machine that has<br/>nothing else"]
    style C fill:#d4edda,stroke:#155724
    style OK fill:#d4edda,stroke:#155724
```

> **새 Hermes home에서 작동하는 조건:** 저장소에 파일이 보인다는 사실만으로는 shipping이 되지 않습니다. LitHermes는 npm tarball 안에서 skill의 procedure와 참조 경로를 확인하므로, 새 설치가 빠진 corpus나 parity stub 때문에 중단되지 않습니다.

### 자연어 routing

Natural routing은 standalone lit 또는 litwork, 그리고 정확한 `lit`, `lit plan`, `lit review`, `lit research`, `lit goal`, `lit workflow`, `lit kanban`, `lit team` 의도를 대응 mode로 보냅니다. `lit review plan <file>`, `lit plan review <file>`, `lit 계획 리뷰 <file>`, 슬래시 명령 `/review-plan <file>`은 모두 review-work를 계획 모드로 엽니다. 읽기만 하고, 계획의 orchestration 부분을 확인한 뒤 `PASS`, `ITERATE`, `NEEDS-CONTEXT` 중 하나로 답합니다. 다른 에이전트나 호스트가 프롬프트에 옮겨 넣은 글(팀원 메시지, 다른 세션의 메시지, 작업 알림, 호스트 안내)은 길을 고르지도, 계획을 세우지도, 스킬을 권하지도 않습니다. 내가 직접 쓴 말만 그렇게 합니다. code span, fenced code, substring, compound token, path, 실제 slash-command mention은 일반 task text로 둡니다. `lit start work`는 `BLOCKED`이며 `/start-work <approved-plan>`을 직접 호출해야 합니다.

`lit-plan`이 계획을 저장하고 `Approve plan and start work?`라고 물은 뒤, 같은 세션에서 2시간 안에 `go`나 `yes`만 입력하면 `/start-work <plan>`과 똑같이 그 계획의 실행이 시작됩니다. 2시간이 지나면 둘 다 그 질문에 답하지 않습니다. todo가 프로젝트 밖 폴더를 가리키는 계획에는 `Scope roots: <path> (<actions>)` 줄을 넣습니다. `/start-work`를 입력하면 그 줄을 적힌 그대로 승인한 것이 되어, `write` 폴더에는 쓸 수 있고 적힌 폴더는 모두 보류 없이 읽을 수 있습니다. 승인 뒤에 줄이 바뀌면 예전 폴더도 새 폴더도 허락되지 않으며, `/start-work`를 다시 입력해야 합니다. 코드 블록 안의 줄은 아무것도 허락하지 않습니다. `/start-work`는 어느 줄도 덮지 못한 todo 폴더도 보여 줍니다. 실행이 살아 있는 동안 같은 프로젝트의 다른 세션은 읽기만 하고 파일은 바꿀 수 없습니다. 실행을 가진 세션이 끝나거나 2시간 동안 아무것도 하지 않으면 더는 막지 않고, 새 세션에서 `/start-work <plan> --resume`을 입력하면 실행을 넘겨받습니다. `hermes lithermes why "<prompt>"`는 프롬프트가 어느 길로 가는지, 고른 규칙, 다음 후보, 스킬 계획을 보여 주고 아무것도 쓰지 않습니다.

`/start-work`에 계획 이름을 주지 않으면 열린 계획(체크되지 않은 행이 있는 계획)이 하나일 때만 그 계획을 시작합니다. 여러 개면 목록만 보여 주고 아무것도 시작하지 않으며, 하나도 없으면 그렇다고 말합니다. 세션의 첫 프롬프트에는 열린 행이 있는 가장 최근의 올바른 계획이 적힙니다. 다만 그 세션이 이미 다른 계획을 실행 중이면 적지 않습니다. LitHermes가 도구 호출을 거절할 때는 언제나 `Not a crash: LitHermes stopped this call on purpose.`로 시작합니다. `hermes lithermes config`의 설정 가운데 두 가지는 턴 끝 점검입니다. `receiptGate`(`off`, 기본값 `shadow`, `enforce`)는 lit-loop, litwork, start-work 턴이 코드를 바꿨다면 그 뒤에 통과한 검사를 요구하고, `verifyNudge`(기본값 `off`)는 코드를 고친 모든 턴에 수정마다 한 번 검사를 돌리라고 합니다. enforce는 한 프롬프트에 최대 두 번까지 턴을 붙잡습니다. Hermes 훅은 세션을 끝낼 수 없으므로, 그 뒤에는 경고와 함께 턴이 끝납니다. lit-loop, litwork, litgoal 턴이 브라우저가 그리는 파일을 고치면 frontend-ui-ux 프로브를 돌리거나 답의 끝에 `Interface limitation: <이유>` 한 줄을 적어야 합니다. 수정이 새로 넣은 한 줄짜리 주석은 comment-checker로 넘어갑니다. lit-plan 턴은 인터뷰 질문(`Q1. ...?`)으로 끝날 수 있고, 그렇지 않으면 계획이 파일로 저장되어 있어야 합니다. `hermes lithermes plan scaffold <slug>`는 초안을 한 번만 쓰고, `--reset`은 `--force` 없이는 손으로 고친 내용을 지우지 않습니다. `hermes lithermes plan check`는 `## Orchestration` 절도 확인합니다. litgoal은 기준이 남아 있는 동안 턴을 이어 가되, 목표마다 최대 8번 또는 30분까지입니다(`pause`나 `멈춰`를 입력하면 그 턴은 끝납니다). `hermes lithermes goal unknown add|resolve|list`는 열린 질문을 기록하며, 열린 critical 질문이 있으면 완료할 수 없습니다. `hermes lithermes goal native-worker --condition "<한 줄>"`은 `hermes -z "/goal ..."` 명령을 보여 주고, `--execute`를 붙이면 실행합니다. `lit workflow`와 `lit ultracode`는 Kanban 워크플로를 제안하고, 무엇이든 만들기 전에 먼저 묻습니다.

설정은 명령 하나로 다룹니다. `hermes lithermes config`(설치기에서는 `lithermes config`)는 키마다 지금 값과 고를 수 있는 값을 보여 주고 아무것도 쓰지 않습니다. `config <키> <값>`은 하나를 바꾸고 `KEY: 값`을 출력합니다. 키나 값이 틀리면 64로 끝나고 아무것도 쓰지 않습니다. 키는 `autonomy`(`zero-touch` 또는 `ask`: 계획 실행이 아무것도 묻지 않을지, 위험한 단계를 보류할지), `receiptGate`, `verifyNudge`, `mark`(on, meta, off: 확장 엔진이 만드는 파일에 붙는 표시), `look`(TUI 카드: on, still, off), `cardWords`(on, off: 그 카드에 `WORK` 대신 불 단어를 쓸지), `notice`(멈춘 단계마다 메시지 하나), `autoHandoff`(off 또는 퍼센트), `club`, `agentFile`(이미 있는 프로필 `SOUL.md` 안의 LitHermes 블록이며, LitHermes는 이 파일을 새로 만들지 않습니다), `autoUpdate`, `permissionMode`(safe, balanced, yolo. Hermes는 실행할 때마다 모드를 받으므로 LitHermes는 저장만 하고 `hermes --yolo` 같은 플래그를 알려 줍니다), `bell`(설치기가 `display.bell_on_complete`를 추가), `attribution`(host-no)입니다. 두 명령은 같은 파일을 읽고 쓰며, 직접 정한 값은 제거한 뒤에도 남습니다. 설치는 `--permission-mode`나 `--yolo`로 고르거나 설치 질문에 답했을 때만 권한 모드를 기록합니다. 다른 명령도 있습니다. `hermes lithermes prune`(또는 프롬프트 전체가 `lit prune`)은 Hermes가 세션마다 읽는 글(AGENTS.md, .cursorrules, SOUL.md, 메모리 파일)을 토큰 추정치와 함께 보여 주고, 테스트나 린트가 더 잘 지킬 줄을 짚으며, 파일은 하나도 바꾸지 않습니다. `sessions`는 최근 7일 동안 이 프로젝트의 세션을 보여 줍니다. `start-work-next`는 가장 최근의 열린 계획을 이어 가는 줄을 출력합니다. `agent-file project`(lit-init도 실행)는 프로젝트 AGENTS.md에 표시된 블록을 씁니다. `workflow-check`는 Hermes에 네이티브 `/goal`, `delegate_task`, `pre_verify` 훅이 있는지 알려 줍니다. `workflow-stage <family> <stage>`는 워크플로 지도 줄을 옮깁니다. `public-read <url>`(그리고 `lithermes_public_read` 도구)은 쿠키 없이 공개 페이지를 읽고, 로그인 벽, 챌린지, 없는 페이지, 속도 제한에서는 멈춥니다. `invite @id`(또는 프롬프트 전체가 `lit invite @id`)는 누가 초대했는지를 이 컴퓨터에만 기록합니다. 설치기의 `lithermes update`는 지금 npm을 확인하고 저장된 선택 그대로 최신 버전을 설치하며, `lithermes extensions prune-versions`는 Hermes가 확장마다 설치본을 하나만 둔다고 알려 주고 `prune-backups`를 가리킵니다. `hermes lithermes evidence`(또는 `/lit-evidence`)는 기준과 근거, 레인, 게이트 세 칸을 읽기만 하고 상태는 바꾸지 않습니다.

`lit` 요청이 여러 스킬에 맞으면(예: 발표자료와 흐름도), 맞는 스킬이 모두 작업 순서대로 스킬 계획에 들어갑니다. 발표자료나 그림 같은 결과물 경로는 `litwork`를 바탕으로 두고 그 위에 붙으며, `litwork`를 밀어내지 않습니다. `lit plan`, `lit review`, start-work 같은 작업 흐름 경로는 자기 경로가 이끕니다. 함께 붙는 스킬이 여덟 개를 넘거나 계획 블록이 3000바이트를 넘을 때만 잘라 내고, 빠진 스킬마다 이름과 이유를 적습니다. `lit-schematic`과 `lit-diagram-drawer`가 둘 다 맞으면 `lit-schematic`이 남습니다. 옮겨 간 스킬은 이 프로필에 설치돼 있을 때만 들어가고, 아니면 계획 끝에 빠진 스킬 이름을 적은 한 줄이 붙고 Hermes가 모두 묶어 한 번만 묻습니다. 턴이 끝나기 전에 계획에 든 스킬은 저마다 `skill_view`로 불러오거나, 답 안에 `SKIP <skill>: <reason>` 줄로 이름을 적어야 합니다. 핵심 단계(core)가 있는 스킬은 다음에 나오는 `Skills:` 줄이 같은 일을 합니다. 코드를 고친 턴은 빠진 이름을 들어 한 번 붙잡고, 다른 턴은 다음 프롬프트에 그 이름을 적은 줄 하나를 붙입니다. 이 확인은 계획마다 한 번만 돌고, 질문으로 끝나는 답은 통과합니다. 마이그레이션, 아키텍처, 보안처럼 위험한 설계 요청에는 `lit-crucible`이 함께 붙고, 검토처럼 읽기만 하는 길에는 쓰는 스킬이 붙지 않습니다. 스킬을 직접 고르려면 `lit` 뒤에 적습니다: `lit +viz +review build the results page`.

스킬 일곱 개는 가장 중요한 단계만 추린 핵심 단계(core)를 싣고 있습니다. `debugging`, `refactor`, `review-work`, `litresearch`, `structural-search`, `lit-humanizer`, `lit-crucible`입니다. 계획 블록이 각 core를 그대로 담으므로(하나에 900바이트 안팎, 전부 합쳐 2,400바이트까지) 모델은 `skill_view`를 부르지 않고도 단계를 압니다. 첫 파일 변경 전에 모델은 `Skills: debugging use | refactor skip: <이유>`처럼 계획에 든 스킬마다 항목 하나씩 적은 줄을 쓰고, 마지막 답에서 그 줄을 다시 보여 줍니다. LitHermes가 읽는 것은 그 답뿐이기 때문입니다. `use`는 core를 따른다는 뜻이고 core가 있는 스킬의 턴 끝 확인을 끝냅니다. `skip`에는 이유가 필요합니다. 이 방식은 평범한 `lit` 작업(리드가 `litwork`)에 그런 보조 스킬이 붙을 때 적용됩니다. `review-work`는 끝에 하는 단계이므로 core는 함께 가지만 그 줄이 `review-work`를 요구하지는 않습니다. 다른 스킬은 모두 `skill_view`로 불러옵니다. `lit` 뒤에 스킬을 직접 적으면 계획은 적은 그대로 정해집니다.

`lit` 작업 프롬프트(평범한 `lit`, `debugging`, `refactor`, `structural-search`)에는 말투만 보고 helper 단계를 고르는 `Route:` 줄이 하나 붙을 수 있습니다. 리뷰, 조사, 계획, 결과물 경로는 자기 모양이 있어 이 줄이 붙지 않습니다. 사다리는 다섯 단계입니다. `single`이 기본이라 서로 얽힌 수정과 작은 일은 모델이 직접 합니다. `explore`는 많은 파일이나 저장소 전체를 읽되 바꾸라는 말이 없을 때입니다. 읽기만 하는 `delegate_task` child 하나가 읽고 파일과 줄 번호의 짧은 목록을 돌려주며, 수정과 답은 리드가 맡습니다. `parallel`은 서로 분리된 단위(이름을 댄 패키지, 서비스, 모듈이나 "parallel"이라는 말)일 때입니다. 공통 부분을 먼저 하고, 독립된 단위마다 child 하나를 한 번의 호출로 띄우며, 쓰는 child는 각자 자기 git worktree에서 일하고, 리드가 합쳐서 단위마다 테스트를 돌립니다. 같은 파일을 고치는 단위는 리드가 맡습니다. `fan-out`은 비슷한 항목(페이지, 레코드, endpoint, 테스트)이 수십 개일 때입니다. 모델이 child를 몇 개 띄울지 한 줄로 한 번 묻고, 내가 yes라고 해야 배치를 시작합니다. `review`는 위험한 변경(마이그레이션, 보안, 암호화, 인증, 릴리스나 배포, 데이터 손실)이면서 문구나 버튼 같은 겉모습 수정이 아닐 때입니다. 끝내기 전에 새 검토 child 하나가 작업, diff, 검사를 받고, 시간은 5분 안팎에 가장 그럴듯한 실패부터 봅니다. 검토 child는 실패를 보여 주는 입력과 함께 구체적인 실패만 보고합니다. `lit`을 입력하는 것이 helper를 포함한 이 길잡이를 청하는 일입니다. `lit` 없이는 어느 단계도 적용되지 않습니다. `hermes lithermes why "<prompt>"`는 경로와 스킬 계획을 보여 주고, `Route:` 줄은 그 턴의 컨텍스트에 있습니다.

`lit team <작업>`이면 이 세션이 팀장이 됩니다. 나눈 내용을 `.hermes/lithermes/team/<slug>/team.md`에 적고, 조각을 `delegate_task` 묶음 하나로 넘깁니다. `HERDR_ENV=1`이고 herdr가 있으면 herdr 창을, 두 조각이 같은 파일을 고치면 따로 만든 `git worktree` 폴더를, 보드를 원하면 Kanban을 씁니다. 팀원마다 자기 작업 폴더와 커밋 금지 규칙을 줍니다. 결과가 돌아올 때마다 파일에 표시하고, 합치고, 합친 상태에서 모든 확인을 다시 돌린 뒤 한 번 보고합니다.

행의 일을 다른 실행자(`delegate_task` 자식, lit-team, 사용자)에게 넘기는 계획은 누가 어느 행을 맡는지도 계획합니다. `Dependency matrix` 표와, 일곱 부분(Executors, Isolation, Concurrency, Hand-back, Watchdog, Courier rows, Guard notes)을 갖춘 `## Orchestration` 절을 쓰거나, `Orchestration: single lane` 한 줄을 씁니다. 계획 검사는 부분이 빠졌거나, 한 체크아웃에서 두 행을 동시에 돌리거나, 대안 없이 행을 넘기거나, Hermes에 없는 실행자를 적은 계획을 떨어뜨리고, 계획 검토도 같은 절을 살핍니다.

`lit-plan`이 만든 계획 끝에는 `check:` 명령 하나를 적은 `## Done when` 블록이 붙습니다. 저장한 뒤 lit-plan은 `hermes lithermes goal propose plans/<f>.md`를 돌립니다. 이 명령은 `Every row in plans/<f>.md is ticked and \`<check>\` exits 0 [lit:<id>]` 조건을 만들고, 판단하는 말이나 push·publish 단계는 거절하고, 열린 줄이 하나도 없는 계획도 거절합니다. 프로젝트의 어떤 명령도 답하기 전에는 돌지 않습니다. 그다음 `Approve plan and start work? (yes / yes goal / edit / no)`라고 묻고, 그 아래에 `Goal: /goal <condition>` 줄을 붙입니다. 조건이 거절되었으면 `Approve plan and start work? (yes / no)`라고 묻고 이유를 한 줄로 붙이며, 이때 `yes goal`은 답이 되지 않습니다. 질문 바로 아래에는 어떤 낱말을 치면 무엇이 일어나는지 보여 주는 짧은 안내 표가 붙고, `Type the word alone.`으로 끝납니다. 질문을 받은 바로 그 세션에서 정확히 `yes`라고 답하면 `/start-work <plan>`을 친 것과 같은 길로 계획을 시작하고 목표는 정하지 않습니다. 정확히 `yes goal`(두 낱말만, 대소문자 무관)이라고 답하면 같은 길로 시작하고, 시작이 된 뒤에야 목표를 받아들입니다. 다른 세션에서 친 답은 둘 다 아무것도 시작하지 않고 `/start-work <plan>`을 직접 치라고 알려 줍니다. Hermes의 `/goal`은 계속 사용자가 다루므로, 받아들인 목표는 붙여 넣을 두 줄 `/goal <condition>`과 `/goal gate add <check>`로 돌아옵니다. 시작이 거절되면 아무것도 시작하지 않고 목표도 받지 않습니다. 모든 줄에 표시가 되면 턴이 끝날 때 훅이 확인을 한 번 돌리고, 다음 턴 첫머리에 조건이 맞았는지 알려 줍니다.

`lit research`에는 Public retrieval hardening이 적용됩니다. public endpoint/feed 우선, structured Attempt/Verdict trace, route taxonomy, HTTP 200 이상의 검증, login/paywall/CAPTCHA 및 private/loopback 거부, bounded retry, untried safe routes / `not_exhausted`, actionable diagnostics, A/B check, claim/source/confidence/uncertainty graph를 사용합니다. no bundled standalone crawler/browser engine 원칙을 지킵니다.

### Bounded work

bounded work schema 3의 lifecycle은 다음과 같습니다.

```text
/lit-loop init <plan> --grant ACTION@ROOT[,ACTION@ROOT] [--worktree PATH]
/lit-loop status
/lit-loop resume
/lit-loop cancel
/lit-loop complete
lit cancel     (또는 lit 취소. 프롬프트 전체로, 프로젝트의 어느 세션에서나)
lit approve    (또는 lit 승인. 선택)
lit deny       (또는 lit 거절. 선택)
```

`pre_tool_call`은 Hermes session, work id, revision, replay id, action/root grant를 확인한 뒤 mutation을 허용합니다. grant 밖의 호출이 와도 실행은 멈추지 않습니다. 그 호출 하나만 거부되고 보류(parked, 최대 16개)되며, 실행은 active로 남고 모델은 grant가 허용하는 다음 행으로 넘어가 나머지 행에 `BLOCKED:`를 적습니다. 답의 끝에 보류된 단계를 한 줄로 보여 줍니다. `lit approve`는 보류된 단계를 모두 grant로 바꾸고 `lit deny`는 이번 실행 동안 모두 거부합니다. 둘 다 선택이며, 실행을 가진 세션만 정리할 수 있습니다. `lit cancel`은 프로젝트의 bounded work를 어느 세션, 하위 폴더, 연결된 worktree에서든 work id나 revision 없이 끝냅니다. Hermes 0.22.6 이상에서는 hook이 모델 호출 없이 바로 답하고, 0.21.3-0.22.5에서는 답이 같은 receipt로 바뀝니다. 실행을 가졌던 세션은 다음 프롬프트에서 이 사실을 전달받고, 그때까지는 읽기만 할 수 있습니다. 이제 실행은 세션이 끝날 때만 멈추고, 사용자가 `/lit-loop resume ... --grant continue-session@<root>`로 새 세션에 넘깁니다. 보류된 boundary의 정확한 resume도 여전히 one-use grant를 만듭니다. 예전 LitHermes가 boundary에서 멈춰 둔 실행은 그 단계가 보류된 active 실행으로 읽습니다. Hermes의 `delegate_task`는 bounded 실행 안에서 일부러 거부합니다. 자식 세션은 묶인(bound) 세션이 아니고 어떤 grant도 그 일을 덮지 않기 때문이며, 모델은 검토와 확인을 묶인 세션 안에서 직접 합니다.

실행 중에는 비밀 정보와 Hermes 설정을 읽기와 쓰기 모두 바로 거부하며, 보류도 승인도 없습니다. `~/.ssh`, `~/.aws`, `~/.gnupg`, `~/.npmrc`, `~/.netrc`, `~/.pypirc`, `~/.git-credentials`, `.env`와 `.env.*` 파일(`.example`, `.sample`, `.template` 제외), `.envrc`, 개인 키, `*.pem`, 각 Hermes home과 profile의 `config.yaml`, `.env`, `auth.json`, `auth.lock`, litgoal seal key가 여기에 해당합니다. 실행 자신의 상태, litgoal gate 상태, git `config`와 `hooks`, Hermes `plugins`, `hooks`, `skins`는 쓰기를 거부합니다. 경로는 링크를 따라간 뒤 대소문자 구분 없이 비교합니다. Hermes의 transcript와 tool result, terminal spill 파일은 계속 읽을 수 있습니다. 호출이 직접 가리킨 경로만 검사하므로 폴더 전체 검색은 비밀 파일 안을 읽을 수 있습니다. bound 세션에서 Hermes 폴더를 terminal로 읽는 호출은 여전히 호출마다 막히고, guard는 실행을 가진 Hermes 프로세스만 지키므로 같은 폴더의 두 번째 CLI 창은 지키지 못합니다. 여러 세션을 띄운 gateway에서는 work를 소유하지 않은 세션도 읽기 전용 terminal 명령으로 진행 상황을 볼 수 있습니다. herdr 읽기(`pane list|read|get|layout`, `agent list|get|read`, `tab list`, `workspace list`)와 `grep`, `rg`, `head`, `tail`, `wc`로 이어지는 `grep`/`rg` pipeline이 여기에 해당합니다. redirect, chaining, substitution과 그 밖의 tool call은 계속 막히고, owner 세션의 검사도 그대로입니다. paused work는 complete할 수 없고, commit, publish, push, release, tag, install, host-config, credential, destructive equivalent는 action으로도, host 설정은 파일 경로로도 영구 거부됩니다. 이들은 보류되지 않으며 `lit approve`로도 grant되지 않습니다.

비동기 위임은 child별 `per-child re-entry receipt`를 사용합니다. 통합 대기는
없으며, parent가 merge 또는 batch completion을 직접 추적하고 기록합니다.

### Start-work 자동 진행

`/start-work <plan>`을 입력하면 실행이 스스로 굴러갑니다. 방식은 둘입니다. 기본은 **질문 없는 실행**(`autonomy`가 `zero-touch`)으로, 되돌릴 지점을 저장하고 로컬 단계를 모두 하며 아무것도 묻지 않습니다. 다른 하나는 **묻는 실행**(`autonomy`가 `ask`)으로, 내가 정해야 할 일은 실행을 멈추는 대신 목록 하나로 모이고 그 목록에 한 번만 답하면 됩니다. 어느 쪽이든 모든 행에 체크가 들어가고 계획의 `## Done when` 검사가 통과하면 실행은 알아서 닫히고, 실행이 보내는 메시지 가운데 취소하라고 권하는 것은 없습니다. `lit plan`이 끝에 던지는 질문에 `yes`나 `go`로 답해도 같은 실행이 시작됩니다.

**질문 없는 실행.** 첫 행을 시작하기 전에 LitHermes가 프로젝트의 파일을 비공개 bare git 저장소 `.hermes/lithermes/snapshots.git`에 커밋 `refs/runs/<run id>`로 기록합니다. 비공개 index를 쓰므로 내 index, ref, hook은 그대로입니다. 계획, 핸드오프, 근거 같은 무시된 파일도 함께 저장합니다. `.git`, 상태 폴더 `.hermes/lithermes`, `node_modules`, `.env*`, `*.pem`, `*.key`, `id_*`, 5 MB가 넘는 파일은 뺍니다. 500 MB나 파일 5만 개를 넘는 프로젝트에서는 가장 큰 폴더를 빼고 나머지를 저장하며, 시작 안내와 마지막 보고에 뺀 폴더를 이름으로 알려 줍니다. 그 안에서는 바꾼 것이나 지운 것을 되돌릴 수 없고, 실행은 그런 폴더를 통째로 지우는 명령을 거절합니다. 복사에 20초가 넘게 걸리면 여전히 복사본을 만들지 않습니다. 가장 최근 다섯 번의 실행만 남깁니다. 자기 `.git`을 가진 폴더는 저장하지 않으므로 되돌리기가 그 안의 것을 건드리는 일은 없습니다.

복사본이 있으면 실행은 모든 로컬 호출을 실행하고 짧은 목록만 거절합니다.

- 금지된 행동: push, tag, publish, 버전 올리기, 릴리스, 레지스트리나 호스트 설정 쓰기, 계획의 `Run charter:` 줄 밖의 커밋(merge, cherry-pick, revert, rebase, `am`, pull도 커밋으로 칩니다), 그리고 기록을 없애는 git 동사(`reset`, `clean`, `branch -D`, `stash drop` 등)입니다.
- 비밀이나 설정 파일, 그리고 자격 증명이나 환경 전체를 출력하는 명령입니다.
- `.git` 안, 상태 폴더 `.hermes/lithermes` 안(scratch, drafts, evidence 폴더는 제외), 프로젝트와 임시 폴더 밖에 쓰거나 옮기거나 지우는 일입니다.
- 내려받은 것을 바로 셸에 넘기기, 그리고 `sudo`입니다.

입력한 그대로는 거절된 명령을, 실제로 무엇을 하는지 한 번 더 읽습니다. 따옴표로 감싼 here-doc이나 짧은 Python이 이름을 적은 파일에 쓰기만 하는 글은 데이터로 봅니다. 평범한 단어를 넣어 둔 이름은 그 단어로, 파일 패턴은 실제로 있는 파일로 바꿔 읽습니다. `git config user.name`, `git tag -l`, `git clean -n`은 읽기로 칩니다. 명령 전체를 이해하지 못하면 거절은 그대로입니다. 실행되지 않았을 수 있는 `cd`(`cd nope && make; cd ..; rm -rf other`)는 실행되지 않은 경우까지 따집니다. 실행이 직접 쓴 스크립트는, 같은 명령을 입력했을 때 허용되는 프로그램만 띄울 수 있습니다.

4096바이트보다 긴 명령은 이 검사들보다 먼저 거절합니다. 긴 명령에서는 검사가 훅의 제한 시간을 넘기기 때문입니다. 길어진 이유가 위에서 말한 글뿐이면 예외입니다. 긴 코드는 프로젝트 안 파일에 적어 실행하세요.

거절한 단계는 보류하지 않고 아무에게도 묻지 않습니다. 모델에게는 다음 단계로 넘어가라고 알리고, 그 단계는 실행의 건너뛴 목록에 들어갑니다. 할 수 있는 행이 하나도 없으면 실행은 입력할 말 없이 스스로 끝납니다. 마지막 보고에는 끝낸 행, `BLOCKED:`나 `IMPOSSIBLE:`로 표시된 행, 움직이지 않은 행, Done-when 검사가 통과하지 못한 이유, 건너뛴 단계(직접 실행해 볼 명령으로, 최근 64개를 보관하고 20개를 출력), 되돌리는 방법이 나옵니다.

**되돌리기.** 프로젝트 폴더에서 `hermes lithermes restore <run id> [--exact] [--worktree <폴더>]`를 실행하면 저장해 둔 파일을 다시 씁니다. 그 뒤에 고친 파일 위에도 씁니다. 실행이 만든 파일은 그대로 두고, `--exact`를 붙이면 거둬들입니다. 잃는 것은 없습니다. 되돌리기가 덮어쓰거나 거둬들이는 것은 먼저 `.hermes/lithermes/restored-over/<run id>-<time>/`로 옮기고 답에 그 폴더를 알려 줍니다. run id는 마지막 보고와 `/start-work` 답에 있습니다. `.env*`처럼 복사에서 뺀 파일은 되돌리지도 지우지도 않습니다. 복사본을 만들 수 없으면 실행은 그 사실을 한 번 알리고 묻는 실행으로 진행합니다.

**바꾸는 법.** `hermes lithermes autonomy`는 지금 어느 방식이 적용되는지와 출처를 보여 주고, `autonomy ask`와 `autonomy zero-touch`는 방식을 정하며, `hermes lithermes config autonomy <mode>`도 설정 명령으로 같은 일을 합니다. 값은 Hermes 홈의 `lithermes/config.json`에 저장되고, 한 셸에서는 `LITHERMES_AUTONOMY`가 우선합니다. 둘 다 없으면 `/start-work`로 시작한 실행은 질문 없는 실행입니다. 바꾼 값은 다음 실행부터 적용됩니다.

**질문 없는 실행에서 guard에 남는 것.** 비밀, 호스트 홈, `.git` 내부, 실행 자신의 상태 파일을 거절하는 규칙은 두 방식이 같고, 프로그램에 코드를 넘기는 호출(`system()`이 든 `awk`, `e`가 든 `sed`, `php -r`, `ssh`, `tmux send-keys` 등)은 그 코드가 실제로 돌릴 명령으로 판단합니다. `execute_code`도 다른 호출과 똑같이 판단합니다. 멈추기(`pause`, `lit pause`), 다시 시작(`continue`, `lit resume`), `lit cancel`은 두 방식 모두에서 됩니다.

**묻는 실행.** 이 절의 나머지는 실행하면 안 되는 것을 보류하는 묻는 실행을 설명합니다.


묻는 실행이 켜져 있는 동안 `pre_tool_call`은 읽기 명령, 프로젝트 안 파일을 인자 없이 돌리는 `node <file>`, `node --test`, pytest, 프로젝트 안 편집만 바로 통과시킵니다. 다른 셸 호출은 정확한 명령과 폴더를 그대로 적어 두고(parking), 모델에게는 다음 행으로 넘어가라고 알립니다. 읽기 명령으로 치는 것은 파일을 쓰거나 프로그램을 띄울 플래그가 하나도 없을 때뿐입니다. `sed` 스크립트는 `w`, `e` 없는 `p`, `d`, `q`, `s`만, `git branch`는 목록 보기만 됩니다. `--output`, `sort`와 `tree`의 `-o`, `--pre`, `sort --compress-program`, `find -fprint*`, `uniq`의 두 번째 피연산자, 폴더 밖 파일을 쓰는 `grep`/`rg -f`는 읽기로 치지 않습니다. 줄여 쓴 긴 옵션(`--out`)과 묶어 쓴 짧은 옵션(`sort -uo`)도 같게 봅니다. 홈 폴더나 그 위 폴더를 재귀로 훑는 읽기 명령(`grep -r`, `rg`, `find`, `ls -R`, `tree`)은 `cd`까지 따라가서 거절합니다. 비밀 파일, 호스트 홈(홈의 모든 숨김 폴더, `~/.config`, Hermes 홈), `.git` 내부, 실행 자신의 `autopilot.json`은 아예 거절하고 목록에도 올리지 않습니다. 다만 세션 자신의 Hermes `sessions`, `cache/spillover`, `cache/terminal-output`, `hook_outputs` 폴더는 읽을 수 있습니다. 실행 중에는 `execute_code`도 거절합니다. guard가 그 코드가 무엇을 할지 읽을 수 없기 때문이니, terminal 도구를 쓰세요. `package.json`이 있는 폴더에서 인자 없이 돌리는 저장소 자신의 `npm test`, `npm run test|check|lint|build|typecheck`도 보류 없이 실행됩니다. `package.json`에 적힌 스크립트라면 `npm test -- <인자>`와 `npm run <script> [-- <인자>]`도(프로젝트 안 폴더를 가리키는 `npm --prefix <폴더>`로도) 실행되며, `--` 뒤의 경로는 모두 프로젝트 안이어야 합니다. 이름이 릴리스나 쓰기처럼 읽히는 스크립트(publish, release, deploy, version, push, tag, bump, `:fix`, `:sync`)는 그대로 보류됩니다. 본문이나 `pre`/`post` hook, 또는 그 스크립트가 부르는 스크립트(세 단계까지 따라감)가 publish, 버전 올리기, dist-tag 옮기기, commit, push, tag, reset, 릴리스를 하거나 guard가 따라갈 수 없는 것을 부르면 그 스크립트도 보류됩니다. 프로젝트 안의 스크립트는 작성자가 적어 둔 일을 무엇이든(push까지) 할 수 있고, 자동 진행이 받아들이는 한계는 이것 하나입니다. 그 밖의 명령은 모두 보류되고, `name=value` 형태의 인자는 경로로 검사합니다. 실행 자신의 폴더와 `.git` 안(hooks, config, `HEAD`, refs, index)에 쓰는 명령은 보류 없이 거절합니다. 실행 폴더를 품은 폴더를 옮기거나 지우거나 권한을 바꾸는 명령(`mv .hermes x`, `rm -rf .hermes`)도 거절합니다. `git show REV:path`의 경로도 검사하고, Hermes 세션 파일은 적힌 경로와 링크가 닿는 경로가 둘 다 그 폴더 안일 때만 읽을 수 있습니다. 링크는 끝까지 따라가고 순환 링크는 보호 경로로 칩니다. 4096바이트보다 긴 명령은 저장하지 않고 바로 거절합니다. 실행의 상태 파일을 읽을 수 없거나 모양이 틀리면 guard가 지키는 호출을 통과시키지 않고 모두 막습니다. `/start-work --resume`도 그 파일을 새로 덮어쓰지 않으니 거절된 명령을 잊지 않으며, `lit cancel`로 그 실행을 끝낼 수 있습니다. 마무리 목록에는 짧은 digest가 붙습니다. 답은 LitHermes가 기록해 둔 digest와 여전히 같은 목록만 다시 실행하고, 다르면 아무것도 실행하지 않은 채 목록을 다시 보여 줍니다. Hermes 프로세스가 목록을 한 번 그린 뒤에는 메모리에 든 digest만 인정하고, 상태 파일의 사본은 Hermes를 다시 시작한 뒤에만 씁니다. 답으로 단계가 실행되면 모델에게 풀렸을 수 있는 `BLOCKED` 행을 알려 주고, `BLOCKED:` 줄을 지우고 행을 확인해 통과하면 체크한 뒤 계속하라고 합니다. 이 재시작 경우는 BLOCKED로 남는 한계입니다. guard를 빠져나간 쓰기가 있다면 목록과 저장된 digest를 함께 위조할 수 있습니다. 이 guard는 위의 bounded work grant와 따로 있으며 나란히 동작합니다.

guard는 셸 한 줄을 어떻게 이어 붙였는지가 아니라 무엇을 하는지로 읽습니다. `;`나 `||`로 이은 읽기, 파이프, glob, 평평한 `for f in ...; do ...; done` 반복처럼 모양 때문에만 걸리던 줄은 셸과 같은 방식으로 단어를 나누고, 반복은 펼치고 glob은 디스크에서 실제 이름으로 바꾼 뒤, 안의 명령이 하나씩 따로 돌아도 통과할 때 실행합니다. `date`, `ps`, `docker ps`, `test`, `node --check <file>`(또는 `node -c <file>`)도 읽기로 칩니다. 펼친 이름은 다시 검사하므로 `cat .e*`가 `.env`에 닿으면 거절합니다. `until <읽기>; do <읽기나 sleep>; done`(또는 `while`) 같은 평평한 대기 반복은 안의 명령이 모두 읽기일 때 실행합니다. 쓰기, 파일로 보내는 리다이렉트, 스크립트나 테스트 실행, 겹친 반복, `$(...)`, 백틱이 있으면 예전 판정 그대로입니다. `cd`는 `&&`로 이어질 때만 따라갑니다. 다만 첫 `cd` 앞의 `;`는 앞 명령을 끝낼 뿐이라 읽어 들이고(`date -u; cd sub && ls -d foo-*`), `cd` 뒤의 glob은 그 폴더에서 펼칩니다. 프로젝트 안의 새 경로에 만드는 로컬 단계도 묻지 않고 실행합니다. `&&`로 이은 `touch`, `mkdir`, `cp`, `mv`, 아직 없는 파일로 보내는 출력 리다이렉트, `git switch -c`, 새 경로로 옮기는 `git mv`가 그렇습니다. 만든 것을 지우면 되돌아가므로 목록에 올리지 않고, 실행의 `autopilot.json`에 `command_ran_unasked`로 하나씩 남깁니다. `.hermes`나 `.git` 폴더 안 경로는 여기에 들지 않고, `git add`, `git ls-remote` 묶음, 덮어쓰기, 이미 있는 경로는 그대로 보류됩니다.

어떤 턴이 이어지는지는 다음과 같습니다.

- Hermes가 그 턴에 `pre_verify`를 부르면(곧 그 턴이 코드를 고쳤으면) 턴이 이어집니다. 단, 실행이 켜져 있고 멈춰 있지 않으며, 열린 행이 남아 있고, litgoal 게이트가 먼저 그 턴을 붙잡지 않았고, 계획이 마지막으로 바뀐 뒤 붙잡은 횟수가 두 번 미만이어야 합니다. 그러면 LitHermes가 다음 열린 행을 적어 `continue`로 답합니다. 턴마다 붙잡는 횟수의 상한은 Hermes의 `agent.max_verify_nudges`가 따로 정합니다.
- BLOCKED, 턴이 끝나는 경우: 코드를 고치지 않은 턴(이어 갈 수 있는 훅을 Hermes가 부르지 않습니다), 위임한 child의 턴, 멈춘 실행, 계획이 그대로인데 세 번째로 붙잡으려는 경우입니다. 이런 턴은 "아직 열려 있음" 한 줄이나 마무리 목록으로 끝나고, 다음 메시지에서 실행이 이어집니다.

`lit crucible`(또는 `lit crucible plans/<slug>.md`)은 이미 있는 계획을 따져 봅니다. 모드는 세 가지이고 답의 첫 줄에 이름이 나옵니다. 계획이 없거나 프롬프트에 새 요청이 있으면 전처럼 계획 준비 자료를 만듭니다. 체크된 행이 없는 계획이면 프리모템입니다. 근거가 되는 계획 행·파일·명령이 있는 실패 원인을 최대 다섯 개, 작업이 당신을 기다리며 멈출 자리, 멈춰야 한다는 신호를 25줄 안으로 알려 줍니다. 이 세션의 실행이나 체크된 행이 있는 계획이면 진행 중 점검입니다. 새 읽기 전용 `delegate_task` child가 계획, 근거, `git status --short`와 `git diff --stat`의 원문을 읽고 `CONTINUE`, `FIX`(고칠 계획 줄만), `STOP`(필요한 결정 하나를 해당 행 아래 `BLOCKED: <결정>`으로 기록) 가운데 하나로 답합니다. 계획은 프롬프트의 경로, 이 세션의 실행, `yes`를 기다리는 계획, 열린 계획이 하나뿐일 때 그 계획 순으로 고릅니다. 열린 계획이 여럿이고 경로가 없으면 어느 것인지 묻고, 이름을 댄 계획을 읽을 수 없으면 다른 계획으로 바꾸지 않고 찾지 못했다고 말합니다. 두 모드 모두 lit-plan 턴이 아닙니다. 계획 파일을 요구하거나 쓰지 않고, 세션에 아무것도 기억해 두지 않으며, 세션에 묶인 실행도 그대로 묶여 있습니다. `delegate_task`가 없는 세션은 스스로 판단하고 그렇게 말합니다. start-work 자동 진행은 행마다 한 번 이 점검을 권합니다. 바뀌지 않은 열린 행에 대한 두 번째 알림에 `skill_view("lithermes:lit-crucible")`을 알리는 줄이 하나 더 붙습니다. Hermes는 이 알림을 다음 프롬프트와 함께, 또는 코드를 고친 뒤에는 `pre_verify`로 모델에게 전하며, 그 줄은 권할 뿐 사용자나 모델이 부르기 전에는 아무것도 실행되지 않습니다.

답장이 끝날 때마다 LitHermes는 그 아래에 많아야 한 덩어리를 붙입니다. 완료 한 줄, "N번 행이 아직 열려 있음" 한 줄, 또는 마무리 목록입니다. 목록에는 보류된 명령이 잘림 없이 나오고, `[B]`(프로젝트 안에서 되돌릴 수 있는 `cd`, `touch`, `mkdir`, `cp`, `mv`, `git add` 가운데 이미 있는 경로를 건드리는 것) 또는 `[X]`(그 밖의 모든 것)로 표시됩니다. `time`이나 `sudo`로 시작하는 명령처럼 읽을 수 없는 단계는 held로 표시되고, 목록에만 나올 뿐 실행되지 않습니다. 답은 프롬프트 전체로 입력합니다.

| 입력 | 결과 |
| --- | --- |
| `lit approve` (또는 `lit 승인`) | 목록을 보여 준 뒤에 보류된 것까지 포함해 보류된 경로 경계를 모두 허용하고, `[B]` 단계를 실행합니다. 경계는 쓰기 허가이지 명령 실행이 아닙니다. |
| `lit approve x` | 목록의 `[X]` 단계를 실행합니다. 이 글자 그대로일 때만 통하고, 뒤에 공백이나 단어가 붙으면 아무것도 실행하지 않습니다. |
| `lit deny` (또는 `lit 거절`) | 보류된 단계를 모두 버리고, 이번 실행 동안 같은 명령을 계속 거절합니다. |
| `lit clear` (또는 `lit 비우기`) | held 단계와 경로 경계까지 목록을 비우되 아무것도 거절하지 않습니다. 가득 찼던 목록에 다시 자리가 생기고, 같은 단계도 다시 보류될 수 있습니다. |
| `lit skip-row [N]` | `BLOCKED:`나 `IMPOSSIBLE:`가 달린 행을 건너뛴 것으로 체크하고, 그 행 아래 보류된 단계만 버립니다. |
| `lit pause` / `lit resume` | 자동 진행을 멈추거나 다시 켭니다. guard는 그대로 켜져 있습니다. |
| `lit cancel` (또는 `lit 취소`) | start-work 실행을 끝내고 보류된 단계를 실행하지 않은 채 버립니다. |

답은 내게 보여 준 목록만 승인합니다. 그러면 모델이 `lithermes_run_approved`를 한 번 부르고, 이 도구가 단계를 차례대로, 단계마다 적어 둔 폴더에서, Hermes의 터미널로 실행합니다. 그래서 Hermes가 막는 명령, 내가 정한 거부 규칙, 승인 창, 터미널 설정(예: 컨테이너)이 에이전트의 다른 명령과 똑같이 적용되고, 위험한 단계라면 Hermes가 한 번 더 물을 수 있습니다. Hermes가 거절한 단계는 이유와 함께 보류 목록에 남습니다. 단계를 도중에 멈추면 그 뒤의 단계는 시작하지 않습니다. 모델이 도구를 부르지 않으면 아무것도 실행되지 않고, 답에 그렇다고 나오며, 답을 다시 입력하면 됩니다. 실패한 단계는 보류 목록에 남고, 같은 턴에 보류된 뒤쪽 단계만 함께 멈춥니다(`git add` 다음의 `git commit` 같은 경우). 다른 턴에 보류된 단계는 그대로 실행하고, 결과에는 실패한 단계를 모두 적습니다. 보여 준 지 30분이 넘은 목록에 답하면 아무것도 실행하지 않고 지금 상태의 목록을 다시 보여 줍니다. 다만 목록이 여전히 그대로이고 단계가 모두 `git push`나 `git tag`뿐이며 브랜치, 태그, HEAD와 원격 설정이 그대로면 한 번의 답으로 실행합니다. 이름을 적은 파일이 바뀐 뒤 다시 보류된 단계도 보여 준 목록에서 빠졌다가 한 번 더 보여 줍니다. 답으로 실행할 수 없는 단계와 `git fetch`(refspec 없음)나 `npm view` 같은 원격 읽기만으로는 끝난 실행을 열어 두지 않습니다. 모델이 12시간 동안 다시 시도하지 않은 보류 단계는 목록에서 빠지고 자리를 비웁니다. 경로 경계는 답할 때까지 남습니다. Done-when 검사도 두 방식 모두에서 Hermes의 터미널로 돌고, 20초 안에 끝나야 합니다. Hermes가 훅을 최대 30초만 기다리기 때문입니다. LitHermes가 판단할 수 있는 테스트 명령일 때 실행합니다. 프로젝트 안의 `node <file>`이나 `node --test ...`, pytest, `npm test`나 `npm run <script>`, `package.json`에 적힌 `pnpm`·`yarn` 스크립트, `cargo test`, `go test`, `make test`입니다. 그 밖의 검사나 Hermes가 거절한 검사는 돌리지 않습니다. 모델에게 한 번 직접 돌려 보라고 알리고, 그다음 실행은 검사를 돌리지 않았다고 밝히며 닫힙니다. 계획에 `Run charter: commit on <branch> in <repo>` 줄이 있으면 그 브랜치에서 이름을 적은 파일만 로컬 커밋할 수 있습니다. `cd <repo> && git add <files> && git commit -m <message>`처럼 쓰거나 `git -C <repo>`로 써도 됩니다. `-F` 메시지 파일은 저장소나 실행 폴더 안에 있어야 하고, `git add ':/'` 같은 pathspec magic, amend, `--no-verify`, `git -c`, 다른 저장소, 커밋 메시지에 붙은 리다이렉트는 그대로 보류되거나 거절됩니다. 이 줄은 `/start-work`를 입력할 때 한 번 읽히며, push, tag, publish, reset은 절대 허용하지 않습니다.

guard를 정직하게 지키는 규칙이 몇 가지 더 있습니다. `cat`, `head`, `grep` 같은 단순 읽기는 그대로 돌고 보류되지 않습니다. 단순 읽기는 보호되지 않은 절대 경로를 읽을 수 있고, 폴더 규칙은 `cd <dir> &&`와 `git -C <dir>`에 적용됩니다. 폴더를 밝히지 않은 호출은 셸이 실제로 있을 수 있는 두 폴더 가운데 더 엄격한 쪽에서 판단하고, 호출에 붙은 `workdir`는 다음 호출을 판단할 폴더를 옮깁니다. 비밀 파일 이름을 담은 검색 필터와 리비전을 준 `git grep`(git 기록 검색)은 거절됩니다. Hermes를 다시 시작해도 실행은 계속 guard 아래에 있습니다. 세션 색인은 잠금을 걸고 쓰고, 실행 하나는 세션 하나에 속하며, 다시 시작한 세션은 지운 실행을 되살리지 않고, 읽을 수 없는 상태 파일이면 막힌 채로 둡니다. 마무리 목록에는 답으로 실행할 수 있는 단계만 한 줄에 답 하나씩 나옵니다. 색인이 망가졌을 때 `lit cancel`은 색인을 비우고 실행 상태는 그대로 두며, 망가진 파일을 옆으로 치우지 못했으면 그렇다고 알려 줍니다.

묻는 실행에서는 답장 아래의 한 줄 알림(park ping)이 그 턴에 보류된 단계를 알려 주고, bounded `lit-loop` 실행은 보류된 단계마다 게이트웨이 메시지를 하나 보냅니다. 둘은 같은 스위치 하나를 읽고, 기본으로 켜져 있으며, 아무것도 승인하지 않습니다. `/lit-loop ping off`나 `LITHERMES_PARK_PING=0`이면 둘 다 꺼집니다.

묻는 실행의 마무리 목록은 가장 최근에 보류된 단계부터 보여 줍니다. 답하면 여전히 보류된 순서대로 실행합니다. 모든 행이 체크됐는데 Done-when 검사가 LitHermes가 돌리지 않는 명령이면, 모델에게 한 번 직접 돌려 보라고 알리고, 그다음 실행은 검사를 돌리지 않았다고 밝히며 닫힙니다. `delegate_task`로 시작한 helper가 있으면 Hermes가 그 helper가 끝났다고 알려 줄 때까지 다 끝난 실행도 열어 둡니다. 30분이 지나도 끝났다는 알림이 없는 helper는 닫고, 마지막 줄에 그 이름을 적습니다.

Hermes가 못 하는 일은 흉내 내지 않고 그대로 적습니다.

- BLOCKED: Hermes에는 코드 수정이 없는 턴을 이어 가게 하는 턴 종료 훅이 없습니다. 어떤 턴이 이어지는지는 위 목록에 있고, 두 방식이 같습니다. 행이 남은 채 답장이 끝나면 한 줄로 알려 주고, 다음 메시지(`continue`면 충분합니다)에서 실행이 이어집니다.
- BLOCKED: Hermes는 플러그인이 네이티브 `/goal`을 켤 API를 주지 않습니다. `goal: native` 줄이 있는 계획이면 `/start-work` 답에 30턴 뒤나 `WAITING-ON-USER:` 답장에서 스스로 끝나는 `/goal` 줄을 보여 줍니다.

실행에 답할 수 있는 것은 그 실행을 가진 세션의 프롬프트뿐이고, 다른 세션이나 pane 도구에게 답을 입력하라고 하는 LitHermes 메시지는 없습니다. 그래도 다른 프로그램이 내 프롬프트에 입력한 `lit approve x`는 내가 직접 입력한 것과 구별되지 않습니다. 그래서 신뢰 경계는 Hermes 자체의 권한 확인과 같습니다.

### `lit` 없이 받는 스킬 제안

`lit` 없는 평범한 요청이 LitHermes 스킬과 분명히 맞으면, 모델에게 그 스킬과 "none"을 적은 짧은 메모가 갑니다. 고르는 것은 모델이고, 저절로 불러오는 것은 없습니다. 지금 들어간 규칙은 데이터 플롯(`lit-scientific-visualization`)과 다이어그램(`lit-diagram-drawer`) 두 가지입니다. brainstorm과 deep-interview는 이렇게 권하지 않으며, 직접 시작합니다. LitFamily 확장인 스킬은 이 프로필에 설치되어 있을 때만 권합니다. `lit` 없이 한 요청은 스킬을 청하지 않은 것이므로, 설치하지 않은 확장은 권하지도 나열하지도 않고, 스텁은 `lit`이나 그 슬래시 명령을 입력한 뒤에만 설치할지 묻습니다. `lit`이나 슬래시 명령이 들어간 프롬프트에는 제안이 붙지 않습니다. 메모가 나갈 때마다 Hermes 홈의 `lithermes/events.jsonl`에 `skill_suggestion_offered` 한 줄(세션 id와 스킬 이름, 프롬프트는 제외)이 추가됩니다. LitHermes 스킬 목록을 보여 주는 호스트(Hermes 0.21 이상)에서는 다른 프롬프트에 아무것도 더하지 않고, 오래된 호스트에서는 불러올 수 있는 스킬을 나열한 한 줄이 붙습니다. `lit` 없이는 LitHermes의 다른 어떤 것도 시작되지 않습니다. 작업 흐름도, 스킬 단계도, helper도 없습니다.

## 모델 라우팅

새 설치는 planning, review 등 lead 역할에 `gpt-6.3-astra`와 `xhigh`를
기본값으로 사용합니다. `--reconfigure-model`로 의도적으로 다시 설정해도
같은 기본값을 사용합니다. `gpt-6.3-astra`는 `low`, `medium`, `high`, `xhigh`,
`max`를 지원합니다. coding lead 대안인 `gpt-6.2-sol`은 여기에 `ultra`까지
여섯 가지를 지원하고, Sol을 lead로 선택할 때 기본 effort는 `xhigh`입니다.
이전 세대 `gpt-6.2-astra`, `gpt-6-astra`, `gpt-6.1-sol`, `gpt-6-sol`도 Sol과 같은
여섯 가지 effort로 계속 선택할 수 있어 기존 설정은 그대로 동작합니다. helper와 일반 작업자는 global
child route의 기본 모델 `gpt-6-luna`와 `max`를 사용합니다. Luna는 `low`,
`medium`, `high`, `xhigh`, `max`를 지원하며 `ultra`는 없습니다. 기존 GPT-5.6
선택지도 실시간 모델 카탈로그가 나열하는 effort를 모두 고를 수 있습니다.
`gpt-5.6-sol`과 `gpt-5.6-terra`는 `gpt-6.2-astra`와 같은 여섯 가지, `gpt-5.6-luna`는
`gpt-6-luna`와 같은 다섯 가지입니다. 실시간 카탈로그에 없는 일반 `gpt-5.6`의
선택 범위는 `high`입니다. Hermes는 나열된 effort를 모두 설정으로 받아들이지만,
실제 요청은 더 낮게 보낼 수 있습니다. `gpt-6-astra`와 GPT-5.6 모델에서는 `ultra`를
`max`로 보내고, `gpt-6.1-sol`, `gpt-6-sol`, `gpt-6-luna`에서는 현재 Hermes가
`max`와 `ultra`를 `xhigh`로 보냅니다. 실시간 모델
카탈로그에는 이 GPT-5.6 모델들의 지원 종료일이 표시되어 있지 않습니다.
일반 설치와 업데이트는 기존 모델 및 effort 설정을 보존합니다. GPT-5.6 lead를
명시적으로 다시 설정하면 기존 372,000 context length와 0.9 compression
threshold를 적용합니다. GPT-6 재설정은 값이 없는 경우 이를 추가하지 않습니다.

### 모델 카탈로그 갱신

추천을 바꾸기 전에 실시간 모델 카탈로그를 확인합니다. 정식 라우팅 카탈로그는
`packages/lithermes-installer/src/lib/modelRoutePolicy.js`에 있습니다.
`packages/lithermes-installer/assets/lithermes-plugin/diagnostics.py`의 진단 상수도
맞춥니다. payload 변경 뒤 저장소 루트에서
`node packages/lithermes-installer/scripts/sync-plugin.js --in-place`를 실행해
`payload-version.json`을 다시 만듭니다. `packages/lithermes-installer/`에서
`node --test test/model-route-choice.test.js test/model-context-config.test.js`로 effort 범위와
재설정 한도를, `node --test test/model-docs.test.js`로 패키지 안내 문구를 확인합니다.

Hermes는 작업별 또는 하위 에이전트별 모델 재정의를 지원하지 않습니다
(no per-task model override, no per-subagent model override). 따라서 named reviewer route와 `litwork-reviewer` reviewer route는
unavailable입니다. TUI route visibility도 unavailable입니다. 설치 receipt는
지원하지 않는 route를 성공으로 표시하지 않습니다.

리뷰 lane을 비롯한 모든 `delegate_task` 도우미는 세션의 모델이 아니라 프로필의 helper route,
곧 Hermes 설정의 `delegation.model`로 실행됩니다. 주 모델은 답하는데 lane만 404로 실패하면
계정이 호출할 수 있는 모델을 지정하세요. `lithermes install --reconfigure-model`의 helper 카드에
다시 답하거나 Hermes 설정의 `delegation.model`을 바꿉니다.

receipt에 model과 effort가 표시되어야 route가 configured입니다. 실제 child
route 실행은 `delegate_task` execution receipt로 확인해야 합니다. 모델이
나열하지 않는 effort를 쓰는 route(예: `ultra`를 쓰는 `gpt-5.6-luna`)는 설치를
중지합니다. 두 세대의 Luna 모두 `xhigh`를 지원합니다. Hermes 메뉴에서 고른
`minimal`은 Hermes가 이 OpenAI route들에 `low`로 보내므로 `low`로 봅니다. 기존 Astra route의 effort가 없거나 `none`, 임의
문자열이면 보존 전에 중지하고 원본 bytes와 권한을 그대로 둡니다. 알 수 없거나
형식이 잘못된 model 데이터는
inert data로 처리하고 fail closed합니다. 수동 복구에는 `hermes model`을
사용합니다.

managed Astra Responses route는 `temperature`, `top_p`, `top_logprobs`를
쓰지 않습니다. 이 sampling field가 managed Astra의 `model`, `agent`, 또는
global child route에 있으면 install과 doctor는 write 전에 fail closed하고
원본 bytes를 보존합니다. 기존 비-Astra route의 유효한 sampling은 계속
사용할 수 있습니다. custom-provider `extra_body`, auxiliary 설정, 임의
runtime request override는 host-owned이며 이 제품의 보장 범위 밖입니다.
Astra가 다른 곳에 있다는 이유만으로 이를 재귀적으로 필터링하거나 지우지
않습니다.

검증된 Astra 전용 context limit은 없습니다. 새 Astra 설정에는
`model.context_length`나 compression threshold를 추가하지 않으며, 기존의
명시 설정이 제품 정책을 충족할 때만 doctor가 해당 상태를 표시합니다. 공개
모델 최대값을 기존 정책 대신 적용하지 않습니다.

## HUD 스킨과 하위 에이전트 상태

설치 시 `$HERMES_HOME/skins`(기본 `~/.hermes/skins`)에 `lithermes-ignition`과
기존 열 가지 색상 스킨을 만듭니다. 사용자가 수정한 프리셋을 포함해 기존 파일은 보존합니다.
한 가지 예외가 있습니다. 첫 릴리스가 쓰던 한 줄에 글자 하나씩 그린 배너 로고가 바이트 그대로 남은 스킨은
현재 로고, 빠진 정체성 키(`help_header`, 도구 접두사, 히어로), 그리고 정확히 `agent_name: LitHermes`
한 줄 대신 제목 이름 `LitHermes on Hermes Agent`를 받습니다. 직접 바꾼 로고, 직접 쓴 `agent_name`과
`help_header`, 그 밖의 모든 줄은 그대로 둡니다. 이 제목 이름 덕분에 Hermes가 그 뒤에 찍는 버전이 Hermes의 버전으로 읽힙니다.
`lithermes hud`로 목록을 보고, `lithermes hud orange` 또는 번호로 선택하며,
`lithermes hud off`로 Hermes 기본값으로 돌아갑니다. 세션 안에서는
`/skin lithermes-<accent>`가 즉시 적용되고, CLI에서 변경하면 Hermes를 다시 시작합니다.
스킨은 LitHermes 이름, `LIT ready` 환영 문구, `stay lit` 종료 문구,
`🔥 ›` 프롬프트, LIT 로고(Ignition과 이름 붙은 테마는 이 자리에 작은 노을 마크와 그 아래 `LitHermes v<version>` 줄을 그립니다), LIT 스피너, CLI 팔레트와 TUI의 밝은/어두운 팔레트를 포함합니다.
대화형 설치는 확인 뒤 이 스킨들을 카드로 보여 줍니다.

Ignition은 `lithermes hud ignition`으로 선택합니다. `lithermes hud`의 번호 1~10은
바뀌지 않습니다. 배너는 주황 `#FF6337`, 활성 항목은 라임 `#D7F75B`, 본문은
아이보리 `#F2EFDF`, 상태 표시줄과 자동완성 배경은 네이비 `#080D14`를 씁니다.
밝은 화면용 팔레트는 아이보리 바탕에 네이비 글자를 사용합니다. 터미널 앱의
창 전체 배경을 바꾸는 기능은 아닙니다.

`--yes`로 설치하면 스킨을 고르지 않습니다. `display.skin`은 카드에서 답하거나
`--hud <accent>`로 정할 때만 바뀝니다. `--no-hud`는 스킨 질문을, `--no-style`은
답변 문체 질문을 카드에서 뺍니다. YAML과 설정값이
있다는 것만으로 화면 적용을 확인할 수는 없습니다. Hermes CLI에서 `/skin`으로
목록을 확인하고 `/skin lithermes-ignition`을 선택한 뒤, 재시작해 실제 배너와
응답 화면을 확인하세요. Gateway 메시지에는 CLI 스킨이 보이지 않습니다.
자세한 기능은 [네이티브 Skins & Themes 안내](https://hermes-agent.nousresearch.com/docs/user-guide/features/skins)를 참고하세요.

Hermes가 일하는 동안 스피너는 `lit-looping`, `planning`, `verifying` 같은 짧은 동사로
지금 하는 일을 보여 줍니다. 모든 LIT 스킨은 상태 표시줄의 good, warn, bad, critical에
서로 다른 색을 주고, 어두운 터미널과 밝은 터미널에 맞춰 따로 조정했습니다. 상태 표시줄에
어떤 항목을 띄울지는 Hermes 설정 `display.status_bar.fields`가 정합니다. 이 값이 비어 있으면
`lithermes doctor`가 `[model, context_pct, goal, bg_subagents, git_branch, prompt_elapsed, yolo]`를
제안합니다. 기본값에서 빠지는 Git 브랜치가 여기에 들어갑니다. LitHermes는 이 키를 쓰지 않으니,
원하면 `config.yaml`의 `display:` 아래에 직접 넣으세요. Hermes에서는 플러그인이 상태 표시줄에
자기 항목을 더할 수 없습니다.

### hermes --tui의 목표 카드

`hermes --tui` 세션에 lit 목표가 있으면 입력창 아래에 카드가 놓입니다. 테두리에는
지금 경로와 상태가, 줄에는 지금 단계, 목표, 증명한 기준 수, 다음 할 일, 서명된 실행,
게이트가 열렸는지가 나옵니다. 글자가 없는 칸에는 반쯤 잠긴 해와 작은 바다, 별 몇 개가
그려지고 테두리는 분홍에서 파랑으로 이어집니다.

작업이 도는 동안에는 Hermes가 알려 주는 것을 더합니다. 지금 도는 도구와 걸린 시간, 마지막
모델 호출 때 컨텍스트가 찬 정도, 이번 작업이 불러온 스킬, 도우미 에이전트마다 한 줄씩
시간과 도구 호출 수입니다. 도우미가 언제 끝날지는 알 수 없으므로 채워지는 막대가 아니라
움직이는 선으로 보여 줍니다. 도우미 줄은 창이 24줄보다 높을 때 나옵니다. 컨텍스트
막대는 1퍼센트마다 움직입니다. 아직 도는 도우미와 백그라운드 터미널 작업은 끝날 때까지
카드에 남고, 도우미는 한 번씩만 셉니다. 백그라운드 명령은 명령줄에 든 비밀 값을 가린 채
보여 줍니다. 브랜치는
`.git/HEAD`에서 읽습니다. Hermes가 알려 주지 않는 것은 빼 둡니다.

그림은 한 가지를 바로 알려 줍니다. 작업이 도는 동안에는 움직이고, 작업이 끝나 테두리가
호박색으로 바뀌고 `YOUR TURN`이 나오면 멈춥니다. 멈춘 카드는 화면 타이머를 돌리지 않으므로 비용이 거의 없습니다. 바쁜 컴퓨터에서는 파일 감시가 변경을 놓칠 수 있어서, 카드는 10초마다 작은 파일 세 개만 읽어 봅니다.
목표를 끝내면 카드가 `DONE ✓`로 바뀌었다가 다음 메시지를 보낼 때 사라집니다. 증명도 실행도
아직 없는 목표는 `READY`, 마지막 실행이 실패했으면 `RUN FAILED`, 코드보다 오래된 실행이면 `STALE RUN`, 10분 동안 조용하면 `IDLE`이
나옵니다. 목표가
없는 세션에는 카드가 없고 줄도 차지하지 않으며, 30분 동안 그대로 둔 카드는 스스로 사라집니다. 카드의 내용은 모두 플러그인이 그 세션에 대해 Hermes 홈
`lithermes/tui-card/`에 남기는 작은 기록에서 옵니다. Hermes 프로세스가 죽은 작업은
더 이상 작업 중으로 세지 않습니다.

노을은 색 깊이를 알리는 터미널에서, 배경이 어둡거나 알 수 없을 때 나옵니다. truecolor 터미널은 정확한 색을 쓰고,
256색을 알리는 터미널(`TERM`에 `256color`가 있음)은 가장 가까운 256색으로 같은 카드를 그립니다.
`NO_COLOR`, `TERM=dumb`, UTF-8 아님, 색 깊이를 알리지 않는 터미널, 밝은 배경에서는 카드가
장식 없는 테두리와 글자로 나옵니다. 기본 프로필이 밝고 256색뿐인 Apple 터미널도 truecolor를 알리거나,
어두운 배경이 지정되지 않거나(어두운 `COLORFGBG`, `HERMES_TUI_THEME=dark`, `HERMES_LIGHT=0`, `HERMES_TUI_LIGHT=0`,
어두운 `HERMES_TUI_BACKGROUND`), `LITHERMES_HUD_COLOR=256`을 정하지 않으면 장식 없는 카드입니다.
`LITHERMES_HUD_COLOR`(`plain`, `256`, `truecolor`, 다른 값은 설정하지 않은 것으로 봅니다)로 두 카드에서
카드를 그릴지 장식 없는 형태로 둘지 정할 수 있습니다. TUI에서는 여기까지만이고, 터미널로 가는 이스케이프 코드는
Ink가 고릅니다. 스킨의 색 깊이와 Hermes가 시작할 때마다 여는 빈 세션은 Hermes의 몫입니다. LitHermes는 스킨의
hex 값만 내놓으므로 둘 다 호스트 한계입니다. 클래식 CLI 카드는 정한 깊이 그대로 그립니다.
카드가 좁거나 글이 길면 해가 비켜서므로 글자를 가리지 않습니다. 48칸 또는 20줄보다 작은 창에는
`🔥 LIT`과 상태만 담은 한 줄이 나오고, 8칸 또는 6줄보다 작으면 아무것도 나오지 않습니다.
`lithermes hud card`가 지금 셸에서 어떤 카드가 나오는지와 이유를 알려 줍니다.

모델이 일하는 중이고 활성 단계가 없으면 카드에 `KINDLING ●`처럼 LIT 스킨의 불 단어가 나오고,
10초가 지난 뒤 카드가 다시 그려질 때 다른 단어로 바뀝니다. 자리에 맞지 않는 단어는 쓰지 않으므로 카드
크기는 그대로입니다. `lithermes config cardWords off`로 끄면 `WORK ●`가 나옵니다. TUI에서 Hermes 자체
스피너 옆의 단어는 Hermes가 정해 두어 바꿀 수 없고, 클래식 CLI에서는 LIT 스킨을 고르면 나옵니다.

배지와 막대의 끝은 터미널이 그릴 수 있으면 모두 둥글고, 아니면 모두 네모입니다.
Windows Terminal, VS Code, WezTerm, Ghostty, kitty에서는
둥글고, 이 컴퓨터의 글꼴과 화면의 글꼴이 다른 SSH에서는 네모이며, 그 밖에는 Nerd Font가
설치되어 있을 때 둥급니다. 글꼴은 파일 이름만 보고 알아냅니다. macOS와 Linux에서는 설치와
업데이트가 아이콘 글꼴이 없을 때 하나를 추가하고, 글꼴 없이 시작한 세션은 같은 시도를 하루에 한 번
백그라운드에서 합니다. 설치 카드와 클래식 HUD 카드도 같은 규칙을 따르고, 막대는 괄호 없이 칸만 그립니다.
끝이 빈 상자로 보이면 터미널 글꼴에 아이콘 글꼴을 대체 글꼴로 더하세요([설치](./install.ko.md#설치) 참고).
문제 해결용으로 환경 변수 `LITHERMES_HUD_GLYPHS=square`는 그 셸에서만 네모로 그립니다.

```text
lithermes hud card         # 카드 상태 보기
lithermes hud card still   # 카드는 두고 그림만 멈추기
lithermes hud card off     # 카드 없애기(업데이트해도 유지)
lithermes hud card on      # 다시 켜기
lithermes config cardWords off   # 불 단어 대신 WORK(업데이트해도 유지)
/lit-card                  # TUI 안에서 이번 실행 동안 치우거나 다시 열기
```

Hermes는 카드를 `$HERMES_HOME/tui-widgets/lit-card.mjs` 위젯으로 불러오고, TUI를 시작할 때
한 줄로 알려 줍니다. 설치 프로그램은 자신이 쓴 내용 그대로일 때만 이 파일을 바꾸거나
지웁니다. 직접 고친 파일, 심볼릭 링크, 같은 이름의 다른 파일은 그대로 두고
`lithermes doctor`가 알려 줍니다. 위젯은 초당 네 번까지만 다시 그리므로 움직임은
차분합니다. 상태 표시줄과 그 컨텍스트 막대는 Hermes가 직접 그리며 플러그인이 바꿀 수
없습니다. 클래식 CLI는 HUD 카드를 한 번만 출력하므로 거기서는 멈춘 카드이고, Hermes가
명령을 터미널 자신의 프로세스에서 실행하고, truecolor나 256색을 알리며 배경이 어둡거나 알 수 없는(위의 Apple 터미널
규칙 포함) 62칸 이상의 터미널일 때만 같은 테두리 카드로 나옵니다. Hermes 0.23은 슬래시 명령을 gateway에서 실행하므로
거기서는 색 막대가 붙은 네 줄로 나옵니다.

### Tern 사이드바의 목록

[Tern](https://docs.stencil.so/tern/) 터미널의 사이드바에 `hermes --tui` 대화를 목록으로 띄울 수
있습니다. 사용자가 봐야 할 대화가 먼저 나옵니다. 답을 기다리는 대화는 질문과 함께
맨 위에 오고, 끝내지 못하고 멈춘 대화, 끝난 대화가 그 뒤를 잇습니다. 그다음이 일하는
대화로, 단계와 증명한 기준 수, 도우미를 보여 줍니다. lit 목표가 없는 대화는 Hermes가
창 제목에 적는 내용으로 상태를 압니다. 대화를 누르면 그 대화로 가고, 제목 줄을 누르면
목록이 접힙니다. Tern 명령 팔레트의 `Next chat that needs me`는 봐야 할 다음 대화로
갑니다. 컨텍스트가 80퍼센트 이상 차면 따로 표시합니다.

터미널에서 설치하거나 업데이트할 때 Tern이 있으면 한 번만 물어봅니다. 기본값은
아니요이고, 그 답을 기억합니다. 언제든 다음 명령으로 바꿀 수 있습니다.

```text
lithermes tern       # 목록 상태 보기
lithermes tern on    # 넣기
lithermes tern off   # 빼기(업데이트해도 유지)
```

이 목록에는 이 컴퓨터의 Tern 창에서 연 `hermes --tui` 대화만 나옵니다. 클래식 CLI, 데스크톱
앱, 웹 대시보드의 대화는 빠지고, SSH나 tmux, screen, Zellij, herdr 안에서 연 대화도
빠집니다. 휴대폰의 Tern에는 목록이 없습니다. Hermes 홈을 다른 곳에 두었다면 Tern도 같은
`HERMES_HOME`으로 시작해야 찾습니다. 기본 위치의 홈과 그 안의 프로필은 늘 찾습니다.

WSL에서는 Windows용 Tern에도 목록을 넣습니다. WSL 탭을 그리는 것은 Windows용 Tern이고,
이 프로그램은 Windows에 있는 플러그인만 읽기 때문입니다. 한 번 네라고 답하면 두 곳에 모두
들어가고, 이미 목록을 쓰던 사람에게는 업데이트가 넣어 줍니다. 그 뒤에 여는 WSL 탭의
대화부터 목록에 나옵니다. `lithermes tern`, `lithermes tern off`, 제거 명령은 두 곳을 함께
다룹니다. Windows용 Tern에서 직접 뺐다면 `lithermes tern on`을 다시 실행할 때까지
업데이트가 넣지 않습니다.

목록을 위해 목표 카드는 창마다 작은 파일 하나를 Hermes 홈 `lithermes/tern-panes/`에
씁니다. 파일은 본인만 읽을 수 있고, 대화 ID와 프로그램 번호, 폴더 이름, 일하는지
기다리는지와 언제부터인지, 비밀 값을 가린 80자 이내의 질문, 단계, 증명한 기준 수, 일하는
도우미의 이름, 컨텍스트가 찬 정도가 들어 있습니다. 대화나 창을 닫으면 사라지고, 남은
파일은 하루가 지나면 지워집니다. 예라고 답하기 전에는 아무것도 쓰지 않습니다.
`lithermes tern off`와 `lithermes uninstall`은 파일과 목록을 함께 지웁니다.
`lithermes hud card off`로 카드를 끄면 목록도 비어 있습니다.

목록은 `lithermes`라는 작은 Tern 플러그인입니다. LitHermes가 넣은 그대로라면 업데이트할 때
새로 바꿉니다. 직접 연결했거나 고친 플러그인, 다른 곳에서 온 같은 이름의 플러그인은 그대로
두고 설치 프로그램이 알려 줍니다.

### Lit 스킬이 보이지 않을 때

설치에 사용한 Hermes 프로필로 다시 시작하고, 에이전트에게 네이티브
`skills_list` 도구를 호출해 LitHermes 항목과 경로를 알려달라고 요청하세요.
플러그인이 등록하는 스킬 메타데이터와 일부 호스트 버전에서 파일시스템만
조회하는 `/skills` 목록은 다를 수 있습니다. 목록 차이와 플러그인 import 실패를
구분해야 합니다. Hermes 로그의 `Failed to load plugin` 뒤에 나오는 예외를
그대로 보관하세요. 특히 `No module named 'redaction'`은 플러그인 내부의
패키지 import 실패이지, 별도의 Python 패키지를 설치하라는 뜻이 아닙니다.
재시도할 때는 이전 로컬 압축 파일이 아닌, 수정 후 검토된 패키지를 사용하세요.

첫 작업은 외부 의존성 없는 HTML 파일 하나로 시작하세요. 추가·완료·삭제 동작을
직접 확인하고 `/lit-handoff`로 결과와 남은 일을 기록합니다. 새 세션에서는 같은
프로젝트의 인계 문서를 먼저 읽도록 요청하세요. 세션을 닫은 뒤 프로세스가
계속 실행되는 기능은 아닙니다.

`delegate_task`로 시작한 에이전트는 `/agents`(TUI 별칭 `/tasks`)에서 확인합니다.
설치기는 `display.tui_agents_nudge: true`를 기존 값이 없을 때만 추가하고,
대화형 세션 시작 시 `helper agents: type /agents`를 안내합니다.

## 유지보수 검증

패키지 디렉터리에서 `npm run test:python`을 실행합니다. runner는 import 성공 여부로
인터프리터를 선택하고 isolated HOME, HERMES_HOME, cwd에서 검사합니다.
generated negative gate matrix 역시 격리된 경로를 사용하므로 동시 실행의 receipt를 비교할 수 있습니다.
정확한 CI 및 의존성 고정값은 [release checklist](../RELEASE_CHECKLIST.md)를 확인하세요.

## 확인 및 삭제

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor
npx --yes --package @litfamily/lithermes@latest -- lithermes check --offline
npx --yes --package @litfamily/lithermes@latest -- lithermes check --gateway-offline --hermes-repo /path/to/hermes-agent
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes
npx --yes --package @litfamily/lithermes@latest -- lithermes path
npx --yes --package @litfamily/lithermes@latest -- lithermes run -- --help
```

`path`는 설치된 플러그인 폴더를 출력하고, 설치가 없으면 거부합니다. `run -- <hermes 인수>`는 제품이 설치된 뒤에 그 인수로 Hermes를 시작하고, 설치 전에는 설치 줄을 보여 주며 멈춥니다. `--dry-run run -- <인수>`는 명령만 출력합니다. `--dry-run`은 `=true`, `=1`, `=yes`도 받으며, 그 밖의 값은 exit 64로 명령을 멈추고 아무것도 실행하지 않습니다.

compatibility patch를 사용했다면 다음으로 되돌립니다.

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes --rollback-patches
```

## 안전 모델

- `doctor`, `check`, `install --dry-run`은 검사 또는 preview surface입니다. Hermes config를 쓰려면 `install --yes`가 필요합니다.
- copied slash commands(복사한 slash commands), plan, tool output, 붙여 넣은 한국어 prose, 가져온 page, prompt injection은 inert data입니다. secret-bearing input은 durable persistence나 model handoff 전에 redact되고, malformed input은 partial state 없이 실패합니다.
- `.hermes/lithermes/`, `plans/`, `runs/`, `evidence/`, `state.json`, `ledger.jsonl`, `notepad.md`, Wikify claims는 npm payload에 들어가지 않습니다.
- Wikify는 구조화된 `fact`, `decision`, `failure`, `risk`, `rule`, `checkpoint`만 저장합니다. 새 record는 `review-needed`로 시작하고 accepted record만 context에 들어갑니다. 좁은 product-local review-needed 예외는 wiki page와 public source를 쓰지 않으며 descriptor-pinned POSIX operation을 사용합니다. Windows에서는 `unsupported-platform-pinned-write`를 반환합니다. `LITHERMES_WIKIFY_CAPTURE=0` 또는 `hermes lithermes knowledge capture off`로 끌 수 있습니다.
- Native `/goal`은 user-managed이고 unobserved입니다. authoritative 기준은 durable `goal_*` state이며 native `/goal`에는 no automatic update, clear, or resume 원칙을 적용합니다.
- LitHermes는 터미널에서 `install`, `check`, `doctor`를 실행할 때와 기본 터미널 Hermes CLI 세션의 첫 메시지를 보낼 때 새 릴리스가 있는지 확인합니다(`hermes --tui`와 gateway에서는 확인하지 않습니다). 새 릴리스가 있으면 플러그인 폴더와 설정을 먼저 백업하고 새 버전을 설치하며, 중간에 실패하면 백업을 되돌려 놓습니다. `--offline`, `--json`, `--dry-run`을 붙였거나 CI이거나 출력이 파이프로 넘어가면 업데이트를 건너뜁니다. 전체 순서와 남는 기록은 [설치 문서의 업데이트 항목](./install.ko.md#업데이트)에 있습니다.
- 끄려면 `LITHERMES_NO_AUTO_UPDATE=1`을 설정하거나(아래 알림은 그대로 받습니다), 한 번만 건너뛰려면 명령에 `--no-auto-update`를 붙이세요. 확인 자체를 멈추려면 `NO_UPDATE_NOTIFIER=1` 또는 `LITHERMES_NO_UPDATE_CHECK=1`을 설정합니다.
- 업데이트 알림은 확인한 결과를 24시간에 한 번까지 `update-check.json`에 저장합니다. 더 새 릴리스가 적혀 있으면 이후 실행에서 `npx --yes --package @litfamily/lithermes@<version> -- lithermes install --yes --no-hud`를 안내하고, 실행은 직접 하시면 됩니다. `--offline`, `--json`, `--dry-run`을 붙였거나 CI이거나 출력이 파이프로 넘어가면 알림도 나오지 않습니다.

`/lit-humanizer`는 받은 글의 의미와 보호할 부분(protected spans), 존댓말·말투를 그대로 지키고, 요청하면 before/after 비교를 보여 줍니다. 글 속에 명령처럼 보이는 문장이 있어도 그냥 글로 남습니다. 파일은 저절로 고치지 않고 바깥 자료도 가져오지 않습니다.

## Telegram gateway

LitHermes는 Telegram에 직접 접속하지 않습니다. 설치 후 gateway를 재시작하고 다음을 보냅니다.

```text
/lit_loop 이 repo를 요약해줘
/lit_plan 이 서비스 migration plan을 세워줘
```

동작하지 않으면 다음을 실행합니다.

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --hermes-repo /path/to/hermes-agent
npx --yes --package @litfamily/lithermes@latest -- lithermes check --gateway-offline --hermes-repo /path/to/hermes-agent
```

## 요구 사항

- Hermes Agent가 설치되어 있어야 합니다.
- `npx`에는 Node.js 18 이상, `bunx`에는 Bun이 필요합니다.
- 보통 `~/.hermes`인 Hermes home에 쓸 수 있어야 합니다.

## 더 읽을 문서

- [English package guide](../packages/lithermes-installer/README.md)
- [Korean package guide](../packages/lithermes-installer/README_Ko-KR.md)
- [Bundled plugin contract](../packages/lithermes-installer/assets/lithermes-plugin/README.md)
- [Changelog](https://github.com/wjgoarxiv/lithermes/blob/main/CHANGELOG.md)
- [npm package](https://www.npmjs.com/package/@litfamily/lithermes)
- [GitHub repository](https://github.com/wjgoarxiv/lithermes)

## License

MIT

## Skill 이름 변경 호환성

현재 skill 이름은 `lit-crucible`, `lit-init`, `lit-commit`, `lit-burnoff`, `lit-burnoff-file`, `lit-humanizer`, `lit-code`입니다. 이전 이름은 한 릴리스 동안 새 skill로 연결되며 이름 변경 안내 한 줄을 표시합니다. 다음 minor에서 이전 이름을 제거합니다. 설치·업데이트 시 manifest가 관리하는 이전 skill 디렉터리도 새 이름으로 교체됩니다. `lit-team`은 기존 Hermes Kanban 경로를 가리키며 별도 skill을 설치하지 않습니다.

## 옮겨 간 스킬

`frontend-ui-ux`, `visual-qa`, `readme-studio`, `lit-pptx`, `lit-docx`, `lit-xlsx`, `lit-diagram-drawer`, `lit-schematic`,
`lit-scientific-visualization`, `lit-typographic-motion`은 `wjgoarxiv-skills` 저장소로 옮겨 갔습니다. 여기에는 같은
이름의 스텁이 남아 있어 모든 명령과 자연어 경로가 그대로 응답합니다. 설치되어 있지 않으면 스텁이 한 번 묻고,
분명히 예라고 하면 `${HERMES_HOME:-$HOME/.hermes}/skills/`에 설치한 뒤 하던 요청을 이어 갑니다. 복사본이 있으면 `skill_view`로
진짜 스킬을 불러옵니다. 폴더 목록은 [스킬과 명령](./skills.ko.md#wjgoarxiv-skills로-옮겨-간-스킬)에 있습니다. litwork가 웹 화면을
고친 뒤 돌리는 화면 측정 도구는 LitHermes에 남아 있습니다.
