<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="./docs/assets/cover-motion-still.webp" /><img src="./docs/assets/cover-motion.webp" width="100%" alt="LitFamily 모션 커버: 노을빛 터미널 화면입니다. LitHermes의 모서리가 둥근 목표 카드가 단계 지도, 증명 게이지, 목표, 실행 기록, 게이트와 함께 화면을 두르고, 가운데는 픽셀 글자 LITFAMILY와 줄무늬 해가 채우며, 일곱 제품 이름 줄에서 LITHERMES가 켜지고, 아래에서는 Hermes 프롬프트에 요청이 입력됩니다." /></picture></p>

# LitHermes

**Keep the work lit.**

LitHermes는 [Hermes Agent](https://github.com/NousResearch/hermes-agent)에 붙여 쓰는 추가 기능입니다. Hermes가 "다 됐어요"라고 말하기 전에 자기 작업을 직접 확인하게 하고, 다음 세션이 멈춘 자리에서 바로 시작하도록 기록을 남깁니다.

<p align="center">
<a href="https://www.npmjs.com/package/@litfamily/lithermes"><img src="https://img.shields.io/npm/v/%40litfamily%2Flithermes?style=flat-square&label=npm&labelColor=080d14&color=ff6337" alt="npm 버전" /></a>
<a href="https://www.npmjs.com/package/@litfamily/lithermes"><img src="https://img.shields.io/npm/dm/%40litfamily%2Flithermes?style=flat-square&label=downloads&labelColor=080d14&color=ff6337" alt="월간 npm 다운로드 수" /></a>
<a href="./LICENSE"><img src="https://img.shields.io/github/license/wjgoarxiv/lithermes?style=flat-square&labelColor=080d14&color=d7f75b" alt="MIT 라이선스" /></a>
<a href="https://github.com/wjgoarxiv/lithermes/stargazers"><img src="https://img.shields.io/github/stars/wjgoarxiv/lithermes?style=flat-square&labelColor=080d14&color=f2efdf" alt="GitHub 스타 수" /></a>
</p>

Hermes에게 기능 하나를 맡기면 코드를 쓰고 끝났다고 말합니다. 그런데 다음 날 보면 테스트는 한 번도 돌지 않았고, 새 세션을 열면 프로젝트 설명을 처음부터 다시 해야 합니다. LitHermes가 있으면 같은 요청에 `lit`만 붙이면 됩니다. Hermes는 이 작업에서 "끝났다"가 무슨 뜻인지부터 적고, 실패하는 테스트를 추가해 통과시킨 다음, 무엇을 확인했고 무엇은 확인하지 못했는지 알려 줍니다. 세션이 닫힐 때는 핸드오프 메모를 남기고, 같은 프로젝트의 다음 세션이 그 메모를 읽고 이어서 일합니다. 이 흐름을 받쳐 주는 장치는 네 가지입니다.
- **받아 낸 "끝".** 목표의 확인 항목이 아직 열려 있는데 답변이 끝났다고 하면 답변 끝에 `⛔ LIT: not done — <이유>` 한 줄이 붙고, 목표는 닫히지 않습니다. 목표를 열지도 않고 스스로 돌린 확인도 통과하지 않은 `lit` 세션이 끝났다고 말해도 같은 줄이 붙습니다.
- **믿을 수 있는 테스트.** 플러그인이 테스트 명령이 종료 코드 0으로 끝나는 것을 직접 보고 서명한 영수증이 있어야 통과로 칩니다. 그 뒤에 코드를 고치면 테스트를 다시 돌릴 때까지 영수증은 오래된 것으로 표시됩니다. 테스트를 지우거나 단언을 빼거나 skip을 달면, 내가 직접 `/lit-accept-tests <이유>`로 받아들이기 전까지 목표는 닫힌 채로 남고, 모델에게는 이를 풀 방법이 없습니다.
- **내일을 위한 메모.** 목표가 있던 세션이 닫히면 `.hermes/lithermes/handoff/`에 핸드오프 카드가 만들어집니다. 같은 프로젝트의 다음 세션이 끝나지 않은 목표를 알려 주고, `lit`만 입력하면 그 목표를 이어받습니다.
- **Hermes Desktop의 패널.** 목표와 게이트가 열렸는지, 여섯 단계 타임라인이 오른쪽 패널에 나타납니다. 기본값은 꺼짐입니다. Hermes Desktop 0.23 이상에서 Capabilities > Plugins로 가서 LitHermes를 켜세요.<br /><br /><img src="./docs/assets/desktop-pane.webp" width="360" alt="Hermes Desktop의 LitHermes 패널. 목표는 Month-end export CI green입니다. 타임라인: Plan은 기준 3개, Runs는 R003, R004, R005가 모두 stale, Review는 막힘 없음, Gate는 이유 9개로 CLOSED, Handoff는 아직 없음, Resume은 새 세션입니다. 기준 세 개는 pending이고, 실행 R005를 인용한 증거 세 줄은 stale로 표시되며, 첫 이유는 실행 뒤에 tally/export.py가 바뀌어 C001 증거 R005가 stale이라고 말합니다." />

<p align="center"><a href="#설치">설치</a> &nbsp; <a href="#빠른-시작">빠른 시작</a> &nbsp; <a href="#만들-수-있는-것">결과물</a> &nbsp; <a href="./docs/guide.ko.md"><img src="./docs/assets/readme/lucide-book-open.svg" width="16" alt="" /> 사용 안내</a> &nbsp; <a href="./docs/skills.ko.md">스킬</a> &nbsp; <a href="./docs/guide.ko.md#안전-모델">안전</a> &nbsp; <a href="./README.md">English</a> &nbsp; <a href="https://www.npmjs.com/package/@litfamily/lithermes">npm</a></p>

<p align="center"><img src="./docs/assets/demo-ko.webp" width="960" alt="LitHermes를 쓰는 Hermes TUI 세션의 무음 반복 영상입니다. 프롬프트 &quot;lit add a --shout flag that prints the greeting in capitals, with a test&quot;에 &quot;Set goal for this lit-loop: /goal ...? (yes / no)&quot; 질문과 답변 안내가 나오고, yes 뒤에 goal_set이 목표 카드를 프롬프트 아래 독에 올립니다. 실패한 실행 R001 ✗ exit 1과 통과한 실행 R002 ✓가 카드에 남고 증명이 1/1이 되어 게이트가 OPEN ✓, 이어서 DONE ✓가 됩니다. 카드는 다음 메시지와 함께 떠납니다." /><br /><sub>요청 하나가 끝나기까지의 한 판입니다. 목표 질문, 독에 뜨는 목표 카드, 서명된 실패와 통과 실행, 열린 게이트, DONE. 카드는 LitHermes의 카드 코드가 직접 그린 출력이고, 그 주변의 Hermes 화면은 다시 그린 것입니다.</sub></p> <!-- demo-gif -->

### 두 가지 사용법

**간단하게.** 평소처럼 요청을 쓰고 앞이나 끝에 `lit`을 붙이세요. Hermes가 목표를 정하고, 실패하는 테스트를 쓰고, 코드를 고친 뒤 결과를 확인하고, 무엇을 확인했는지 알려 줍니다. `lit`은 앞에 붙이든 끝에 붙이든 똑같이 동작합니다. 끝에 붙이면 그 앞의 말이 목표가 되므로, 테스트 명령이 있는 프로젝트에서는 `로그인 버튼 고쳐줘 lit`도 `lit 로그인 버튼 고쳐줘`와 똑같이 목표 질문을 받습니다. `lit-loop`과 `litwork`도 끝에 붙일 수 있고, `lit continue`만 쓰면 새 목표를 묻지 않고 하던 일을 이어 갑니다. `lit` 없는 요청은 그대로 둡니다([그래도 적용되는 것](#스킬과-helper-단독으로)). 대부분의 일은 이것으로 충분합니다.

```text
src/dates.py의 날짜 파싱 버그 고쳐줘 lit
```

**본격적으로.** 큰 작업은 한 단계씩 밟아 갑니다. 앞 단계의 결과를 다음 단계가 이어받고, 필요 없는 단계는 건너뛰어도 됩니다.

| 단계 | 입력 | 하는 일 |
| --- | --- | --- |
| 1. 넓게 보기 | `lit brainstorm <질문>` | 선택지를 넓게 펼친 뒤 장단점과 함께 몇 개로 추립니다 |
| 2. 구체화 | `/deep-interview <아이디어>` | 만들 수 있을 만큼 목표가 분명해질 때까지 Hermes가 묻습니다 |
| 3. 계획 | `lit-crucible <접근법>` 또는 `lit plan <작업>`, 그다음 `/review-plan <계획 파일>` | crucible은 접근법의 약점부터 찌르고 살아남은 것을 계획으로 넘깁니다. `lit plan`은 코드는 건드리지 않고 계획 파일을 씁니다. `/review-plan`은 만들기 전에 그 계획을 검토합니다 |
| 4. 실행 | `/start-work <계획 파일>` 또는 `/lit-loop <작업>` | 테스트와 확인을 거치며 작업합니다 |
| 5. 검토 | `/review-work` | 검토자 다섯이 변경을 따로 읽고, 찾은 문제부터 말합니다 |
| 6. 넘겨주기 | `/lit-handoff` | 결과와 다음 할 일을 프로젝트의 `HANDOFF.md`에 남깁니다 |

설치는 한 줄이고, 그다음 Hermes를 다시 시작하면 됩니다(자세한 내용은 [설치](#설치)에 있습니다): `npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-style`

## 만들 수 있는 것

LitHermes가 보여 주는 것은 일 그 자체입니다. 상태가 눈에 보이는 목표, 왜 닫혀 있는지 말해 주는 게이트, 그리고 내 답을 기다리는 짧은 목록이요. 아래 그림은 모두 LitHermes가 직접 낸 출력이며, 임시 Hermes 홈에서 패키지를 돌려 담았습니다.

### 설치는 질문부터

설치 프로그램은 카드를 하나씩 보여 주며 묻고, 카드마다 기본값을 둡니다. 모델 경로를 확인하기 전에는 아무것도 쓰지 않고, 마지막에는 무엇을 설정했고 이 호스트에서 무엇을 쓸 수 없는지 영수증으로 알려 줍니다.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/install-lead.webp" width="400" alt="LIT 노을 마크 아래, 설치 프로그램의 Lead model 카드가 뜬 터미널. gpt-6.3-astra xhigh가 기본값으로 표시되어 있습니다." /><br /><b>쓰기 전에 먼저 묻는 설치 프로그램</b><br /><sub>기본값이 표시된 Lead model 카드. 새로 설치하면 <code>gpt-6.3-astra</code> <code>xhigh</code>가 기본값으로 표시되어 앞섭니다.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/install-receipt.webp" width="400" alt="설치 영수증 카드가 뜬 터미널: 플러그인 경로, 모델 설정 갱신, 경로, 호스트가 제공하지 않는 설정, 다시 시작 단계." /><br /><b>마지막에 남는 영수증</b><br /><sub>설치한 것, 이 호스트에서 쓸 수 없는 것, 남은 단계 하나.</sub></td></tr>
</table>

### 목표를 정직하게

LitHermes의 목표에는 기준이 있고, 기준마다 서명된 테스트 실행이 붙어야 "완료"가 됩니다. 카드는 이를 클래식 CLI와 Ink TUI에서 보여 주고, 게이트가 바뀌면 토스트가 따라옵니다.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/card-working.webp" width="400" alt="세 기준 중 두 개가 증명된 목표 카드. 서명된 실행 R001과 게이트가 기다리는 다음 일이 보입니다." /><br /><b>목표 카드</b><br /><sub><code>/lit-loop</code>의 응답 아래에 뜹니다: 단계 지도, 증명 2/3, 실행 R001, 게이트가 기다리는 것.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/card-stale.webp" width="400" alt="파일이 바뀐 뒤의 목표 카드: 실행 R001이 stale로 표시되고 다음 단계가 src/parse.mjs를 가리킵니다." /><br /><b>실행이 낡으면</b><br /><sub>실행 뒤에 소스 파일이 바뀌어, 다시 실행할 때까지 게이트가 닫혀 있습니다.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/card-done.webp" width="400" alt="완료된 목표 카드: 세 기준 모두 증명, 실행 R002 통과, 게이트 열림." /><br /><b>완료는 게이트가 열린 것</b><br /><sub>세 기준 모두, 나중 실행은 통과.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/tui-working.webp" width="400" alt="Ink TUI의 같은 목표: 보조 레인 세 개, 불러온 스킬, 컨텍스트 사용량, 브랜치." /><br /><b>Ink TUI의 같은 목표</b><br /><sub>호출 수가 붙은 보조 레인, 불러온 스킬, 컨텍스트 사용량, 브랜치.</sub></td></tr>
<tr><td colspan="2" valign="top"><img src="./docs/assets/showcase/toasts.webp" width="820" alt="게이트 토스트 하나의 세 모습: 다음 단계와 함께 닫힘, 실행이 낡아 닫힘, 열림." /><br /><b>게이트 토스트 하나의 세 모습</b><br /><sub>다음 단계와 함께 닫힘, 낡은 실행 때문에 닫힘, 그리고 열림. Ink TUI와 Desktop에서는 제자리에서 바뀌고, 클래식 CLI는 바뀔 때마다 한 줄씩 찍습니다.</sub></td></tr>
</table>

### 쉬었다 돌아오면

`lit adhd`는 Hermes 세션과 계획, git 기록을 읽어 여섯 줄로 답합니다. 카드는 기본이 한국어이고, `--en`을 붙이거나 "영어로"라고 쓰면 영어로 나옵니다. `lit adhd 자세히`(또는 `lit adhd detail`)는 보드를 엽니다.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/adhd-verdict-ko.webp" width="400" alt="lit adhd 입력과 한국어 판정 카드: 지금 할 일 하나, 입력할 것, 이유, 다음에 기다리는 것." /><br /><b>lit adhd</b><br /><sub>지금 할 일 하나, 입력할 것, 그 이유, 그 뒤에 기다리는 것.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/adhd-verdict-en.webp" width="400" alt="lit adhd --en 입력과 같은 판정 카드의 영어판." /><br /><b>lit adhd --en</b><br /><sub>--en을 붙이면 같은 카드가 영어로 나옵니다.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/adhd-board.webp" width="400" alt="lit adhd detail --en 입력과 영어 보드가 뜬 터미널: 지금 할 일, 한눈에 보기, 마일스톤, 최근 끝낸 일, 남은 일, 잊지 말 것, 로드맵." /><br /><b>lit adhd detail --en</b><br /><sub>마일스톤, 남은 일, 잊지 말 것, 계획 게이지. 플래그가 없으면 보드도 한국어입니다.</sub></td><td width="50%" valign="top"></td></tr>
</table>

### 계획은 질문 없이 끝까지 실행됩니다

`/start-work <계획 파일>`은 계획을 한 줄씩 실행하며 도중에 아무것도 묻지 않습니다. `lit plan`이 끝에 던지는 질문에 `yes`나 `go`로 답해도 같습니다. 첫 줄을 시작하기 전에 LitHermes가 프로젝트를 비공개 저장소 `.hermes/lithermes/snapshots.git`에 복사해 두고, 내 git은 건드리지 않습니다. 복사에서는 `.git`, `node_modules`, `.env*`, `*.pem`, `*.key`, `id_*`와 5 MB가 넘는 파일을 뺍니다. 500 MB나 파일 5만 개를 넘는 프로젝트는 복사하지 않고, 마지막 다섯 번의 실행만 남깁니다. 그 뒤 실행은 로컬 단계를 모두 스스로 하고 짧은 목록만 거절합니다. push, 태그, 배포, 버전 올리기, 릴리스, 기록을 고쳐 쓰는 git 명령, 계획의 `Run charter:` 줄 밖의 커밋, 비밀과 설정 파일, `.git`과 LitHermes 자체 상태 폴더와 프로젝트 밖에 쓰기, 내려받은 것을 바로 셸에 넘기기, `sudo`입니다. 거절한 단계는 보류하지 않고 아무에게도 묻지 않습니다. 실행이 닫힐 때 보고 하나에 끝낸 행, `BLOCKED:`나 `IMPOSSIBLE:`로 표시된 행, 건너뛴 단계(직접 실행해 볼 수 있는 명령으로), 되돌리는 방법이 함께 나옵니다.

**되돌리기.** 되돌리는 명령은 프로젝트 폴더에서 실행하는 `hermes lithermes restore <run id>`이고, 보고에 실제 id가 찍혀 있습니다. 저장해 둔 파일을 다시 쓰고, 실행이 만든 파일은 그대로 둡니다. `--exact`를 붙이면 그 파일도 지웁니다. 비밀 파일은 처음부터 저장하지 않았으니 되돌리기도 건드리지 않습니다.

**바꾸는 법.** 직접 시작한 실행은 기본이 질문 없는 실행입니다. `hermes lithermes config autonomy ask`로 바꾸면 내 실행도 묻는 방식이 되고, `config autonomy zero-touch`로 기본값을 되돌리며, `hermes lithermes autonomy`는 지금 적용되는 쪽을 보여 줍니다. 값은 Hermes 홈의 `lithermes/config.json`에 저장되고, 한 셸에서는 `LITHERMES_AUTONOMY`가 우선하며, 바꾼 값은 다음 실행부터 적용됩니다. git이 없거나 프로젝트가 너무 커서 복사할 수 없으면 실행은 그 사실을 한 번 알리고 예전처럼 묻는 방식으로 진행합니다.

**묻는 실행.** `ask`에서는 실행의 허락 범위 밖 호출을 실행하지 않고 보류하며, 실행은 할 수 있는 행을 계속합니다. 끝나면 보류된 명령을 전체 그대로 보여 주는 목록 하나가 나옵니다. 되돌릴 수 있는 로컬 단계는 `[B]`, 나머지는 `[X]`입니다. 답은 프롬프트 전체로 합니다. `lit approve`는 `[B]` 단계를, `lit approve x`는 `[X]` 단계를 실행하고, `lit deny`는 목록을 비우고, `lit skip-row [N]`은 나를 기다리는 행을 건너뜀으로 표시합니다. 범위를 정한 `/lit-loop` 실행은 언제나 이렇게 묻고, `/lit-loop ping on`을 켜면 보류된 단계마다 메시지가 하나씩 옵니다. 아래 그림 중 처음 세 개는 묻는 실행이고, 마지막은 질문 없는 실행의 종료 보고서입니다.

두 방식 모두 비밀과 Hermes 설정은 거절하고 보류하지 않으며, `pause`(또는 `lit pause`)는 진행을 멈추고 `continue`(또는 `lit resume`)는 다시 시작하고 `lit cancel`은 실행을 끝냅니다. `lit`이나 슬래시 명령을 입력하지 않으면 아무것도 시작되지 않습니다.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/park-ping.webp" width="400" alt="보류된 쓰기를 알리는 gateway 메시지. lit approve, lit deny, lit cancel이라는 답이 적혀 있습니다." /><br /><b>보류된 단계가 알려 옵니다</b><br /><sub><code>/lit-loop ping on</code>을 켜 두면: 보류된 단계마다 메시지 하나, 무엇이 기다리는지와 입력할 말.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/ap-inbox.webp" width="400" alt="실행 끝의 목록: 릴리스 단계는 X, 로컬 단계는 B로, 각각 전체 명령과 다섯 가지 답이 적혀 있습니다." /><br /><b>실행 끝의 목록</b><br /><sub><code>/start-work</code> 실행: 릴리스 단계는 [X], 로컬 단계 두 개는 [B]로, 각각 전체가 보이고 정리할 답이 붙어 있습니다.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/ap-approve.webp" width="400" alt="lit approve가 B 단계 두 개를 실행하고 X 단계 세 개를 다시 나열합니다." /><br /><b>lit approve</b><br /><sub>[B] 단계 두 개를 실행하고 [X] 릴리스 단계를 다시 나열합니다.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/ap-end-report.webp" width="400" alt="질문 없는 실행의 종료 보고서입니다. 끝난 행, 막힌 행, 직접 실행하라고 넘긴 거부된 단계, 되돌리는 명령이 보입니다." /><br /><b>질문 없는 실행의 종료 보고서</b><br /><sub>답을 기다리는 것은 없습니다. 끝난 행, 막힌 행, 직접 실행할 단계 목록, 되돌리는 방법이 함께 나옵니다.</sub></td></tr>
</table>

### 도면, 발표자료, 문서, 화면, 영상

이런 것을 만드는 스킬 열 개는 `wjgoarxiv-skills` 선반에 있는 LitFamily 확장이라, 쓰는 것만 골라 LitHermes 옆에 설치하면 됩니다. 이름과 설치 방법은 [확장](#확장)에, 목록은 [스킬과 명령](./docs/skills.ko.md#wjgoarxiv-skills로-옮겨-간-스킬)에 있습니다.

## 왜 LitHermes인가요

Hermes Agent는 눈앞의 일은 잘 해내지만, 일이 한자리에서 끝나지 않으면 곤란해집니다. 대화는 압축되고, 터미널은 닫히거나 gateway가 다시 시작되고, 다음에 앉으면 무엇을 정했는지, 무엇을 정말 확인했는지, 어디까지 하다 말았는지부터 되짚어야 하죠. 게다가 "다 됐습니다"가 모델의 말뿐인 경우도 많습니다.

LitHermes는 세션마다 따라갈 순서를 주고 그 기록을 남기며, 큰 변경은 `lit plan`으로 계획을 먼저 세워 승인한 뒤에 고칩니다. 목표와 계획과 근거가 디스크에 남으니 새 세션은 그 기록을 읽고 바로 이어 갑니다. 모델과 도구, 로그인은 여전히 Hermes가 맡고, LitHermes는 그 위에 일하는 방식을 더합니다.

결과를 믿고 쓸 수 있어야 하는 일에 이미 Hermes를 쓰는 분께 맞습니다. 테스트를 계속 통과해야 하는 코드, 다른 사람에게 건넬 보고서와 발표자료, 출처가 필요한 조사 같은 일이요. 한자리에서 끝나지 않는 일, 책상에서 시작해 나중에 휴대폰으로 gateway를 통해 확인하는 일에서 특히 도움이 됩니다.

## 설치

Hermes Agent와 Node.js 18 이상, 그리고 Hermes 홈(기본 `~/.hermes`)에 쓸 권한이 필요합니다. 이 문서는 `@litfamily/lithermes@1.1.5` 기준입니다. 아무 터미널에서나 실행하세요.

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-style
```

| 부분 | 설치 프로그램이 하는 일 |
| --- | --- |
| 플러그인 | Python 플러그인을 Hermes 홈에 복사하고, `config.yaml`을 백업한 뒤 그 파일에서 플러그인을 켭니다 |
| 모델 경로 | 새 홈이라면 계획과 리뷰용 하나, 도우미용 하나를 씁니다. 이미 골라 둔 모델은 그대로 둡니다 |
| 스킨 | Ignition 스킨과 LIT 스킨 열두 개를 더합니다 |
| `--yes`, `--no-style` | 중간에 묻지 않고 끝까지 진행하고, 답변 문체는 그대로 둡니다 |

끝나면 Hermes CLI와 실행 중인 gateway를 다시 시작하세요. Hermes는 시작할 때만 새 플러그인을 불러옵니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/screens/install-dark.webp" /><img src="./docs/assets/screens/install-light.webp" width="960" alt="demo — lithermes install이라는 제목의 터미널 카드. ~/demo $ lithermes install --yes --no-style --offline --no-patch-installed-hermes 다음에 INSTALL RECEIPT가 나옵니다. &quot;Status Ready for Hermes&quot;, &quot;Package Installed LitHermes&quot;(버전 번호 포함), &quot;Plugin ~/.hermes/plugins/lithermes&quot;, &quot;Model config updated&quot;, &quot;Auto-compaction unavailable (Hermes 0.23.0 exposes ratio-only compression; no exact 650K trigger schema)&quot;, &quot;Concurrency hard (per batch 20; async batches 3; potential children 60)&quot;, &quot;Recursion hard (depth 1, flat)&quot;입니다. 흐린 “…” 줄은 잘라 낸 경로와 스킨 줄이고, 그 뒤에 &quot;TUI card PASS (on)&quot;, &quot;Next Restart any running Hermes gateway to load new plugins.&quot;와 &quot;LitHermes is installed; restart Hermes to load the new plugin&quot;가 이어집니다." /></picture></p>

*스크래치용 Hermes 홈에서 실제 설치 프로그램으로 얻은 출력입니다. 밖으로 아무것도 나가지 않도록 오프라인으로 실행했고, 일부 줄은 잘랐습니다. 다른 화면은 [둘러보기](./docs/tour.ko.md)에 있습니다.*

**설치 전에 살펴보기.** `install --dry-run`은 바뀔 내용을 모두 보여 주고 아무것도 쓰지 않습니다. 평소 환경을 건드리지 않으려면 설치 전에 `HERMES_HOME`을 비어 있는 새 디렉터리로 지정하고 Hermes를 시작할 때도 같은 값을 쓰세요. 이때 모델 경로가 unavailable로 나올 수 있는데, 플러그인이 제대로 들어갔는지는 `lithermes doctor --offline`이 알려 줍니다. [옵션 하나하나, 시험용 프로필, 검토한 `.tgz`로 설치하기](./docs/install.ko.md).

**코딩 에이전트에게 맡기기.** [이 프롬프트](./docs/install.ko.md#코딩-에이전트에게-설치-맡기기)를 주면 에이전트가 환경을 확인하고, 승인을 기다렸다가 공식 패키지를 설치하고, 오프라인 점검 결과를 알려 준 뒤 재시작은 사용자에게 남겨 둡니다. 설치 프로그램에서 같은 순서를 바로 읽게 할 수도 있습니다. `lithermes install --agent`는 그 순서를 출력만 하고 아무것도 쓰지 않습니다.

## 확장

LitHermes의 코어는 그 자체로 완성되어 있고, 혼자서도 제대로 돌아갑니다. 계획, 루프, 목표, 검토, 조사, 핸드오프, 문장 다듬기가 모두 이 패키지에 들어 있고, 파일을 만드는 스킬 열 개는 LitFamily 확장이 되어 확장 선반 [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills)에 있습니다. 쓰는 것만 골라 LitHermes 옆에 설치하면 LitFamily를 온전히 쓸 수 있습니다.

| 용도 | 확장 |
| --- | --- |
| 발표자료와 문서 | `lit-pptx`, `lit-docx` |
| 스프레드시트 | `lit-xlsx` |
| 그림 | `lit-diagram-drawer`, `lit-schematic`, `lit-scientific-visualization` |
| 디자인 | `frontend-ui-ux`, `visual-qa` |
| 영상 커버 | `lit-typographic-motion`, `readme-studio` |

패키지 안에는 `litwork`, `lit-plan`부터 `review-work`, `lit-handoff`, `lit-humanizer`까지 코어 스킬 32개가 들어 있고, `lit`으로 여는 모든 경로가 이 스킬들 위에서 돕니다. 확장 열 개는 패키지에 같은 이름의 스텁만 남겼습니다. 아래 그림에는 이 두 부분과 선반의 패밀리, 그리고 `lithermes extensions install`이 확장 하나를 프로필에 들이는 네 단계(확인, 옮겨 두기, 복사, 영수증)가 함께 있습니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/diagrams/core-extensions.ko.dark.png" /><img src="./docs/assets/readme/diagrams/core-extensions.ko.light.png" width="960" alt="LitHermes 패키지에는 다섯 묶음(일 굴리기, 검토하기, 생각하고 조사하기, 이어 가기, 문장과 코드 도구)으로 나눈 코어 스킬 32개와 확장 스텁 10개가 들어 있다. 스텁은 wjgoarxiv-skills 선반의 variants/lithermes/&lt;id&gt;를 가리키고, 선반에는 decks, documents(lit-docx와 lit-xlsx), figures, design, video-covers 다섯 패밀리에 열 스킬이 있다. lithermes extensions install &lt;id&gt; --yes는 네 단계로 하나를 들인다. Hermes가 스킬을 읽는 폴더에 같은 이름의 스킬이 있는지 보고 겹치면 멈추고, 예전 skills/&lt;id&gt;를 extension-backups/로 통째로 옮기고, 비워진 자리에 Hermes판을 복사하고, 영수증 .litfamily-extension.json을 남긴다. 나머지 동사는 list, check, update, remove, prune-backups다." /></picture></p>

**명령으로 설치하기.** 확장마다 Hermes판이 있고, `variants/lithermes/` 아래 폴더 하나가 스킬 하나입니다. 아래 한 줄로 프로필에 들이고 새 Hermes 세션을 열면 잡힙니다. 터미널에서는 계획을 보여 준 뒤 `Install now? [y/N]`으로 한 번 묻고, Hermes도 발표자료 같은 것을 부탁하면 똑같이 한 번만 묻습니다. `--yes`는 스크립트에서 이 질문을 건너뜁니다.

```sh
npx --package @litfamily/lithermes@latest -- lithermes extensions install lit-pptx --yes
```

| 단계 | 하는 일 |
| --- | --- |
| 확인 | Hermes가 스킬을 읽는 폴더를 모두 살피고, 같은 이름의 다른 `lit-pptx`가 있으면 멈추고 그 경로를 알려 줍니다 |
| 옮겨 두기 | 예전 `skills/lit-pptx/`를 프로필의 `extension-backups/`(Hermes가 스킬을 읽는 어느 폴더에도 속하지 않는 곳)로 통째로 옮깁니다 |
| 복사와 영수증 | 비워진 자리에 스킬을 복사하고 작은 영수증 `.litfamily-extension.json`을 남깁니다 |

이 명령은 선반의 얕은 사본을 자기 캐시 폴더에 두고, 이미 받아 둔 사본이 있으면 `--from <경로>`로 그것을 씁니다. `extensions list`, `check`, `update --yes`, `remove <id> --yes`, `prune-backups --yes`로 복사본을 관리하고, `lithermes doctor`는 check 요약을 한 줄로 보여 줍니다. 동사마다 하는 일은 [스킬과 명령](./docs/skills.ko.md#wjgoarxiv-skills로-옮겨-간-스킬)에 있습니다.

**손으로 복사하기.** 명령 없이 해도 단계는 같습니다. 선반을 한 번 받아 두고(`git clone https://github.com/wjgoarxiv/wjgoarxiv-skills.git`), `ID`에 원하는 스킬 이름을 넣어 나머지 줄을 bash나 zsh에 붙여 넣으세요.

```sh
H="${HERMES_HOME:-$HOME/.hermes}"; ID=lit-pptx; SRC="$PWD/wjgoarxiv-skills/variants/lithermes/$ID"
[ -e "$H/skills/${ID:?}" ] && echo "taken: $H/skills/$ID" || echo "free: $H/skills/$ID"; grep -rlE --include=SKILL.md "^name: *[\"']?${ID}[\"']? *\$" "$H/skills" .hermes/skills .agents/skills 2>/dev/null; grep -A3 -E '^ *(external_dirs|create_dir):' "$H/config.yaml" 2>/dev/null
if [ -e "$H/skills/${ID:?}" ]; then mkdir -p "$H/extension-backups" && B=$(mktemp -d "$H/extension-backups/$(date +%Y%m%d-%H%M%S)-XXXX") && mv "$H/skills/$ID" "$B/" && echo "moved aside: $B/$ID"; fi
if [ -e "$H/skills/${ID:?}" ]; then echo "stopped: $H/skills/$ID is still there"; else mkdir -p "$H/skills" && cp -R "$SRC" "$H/skills/$ID" && echo "copied: $H/skills/$ID"; fi
printf '{"id":"%s","source":"%s","variant":"lithermes","installed_at":"%s"}\n' "${ID:?}" "$(printf %s "$SRC" | sed 's/[\\"]/\\&/g')" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$H/skills/$ID/.litfamily-extension.json"
```

복사본은 프로필의 `skills/` 폴더에 LitHermes와 따로 놓이므로, 업그레이드나 삭제가 복사본과 영수증을 건드리지 않습니다. 손으로 업데이트하려면 선반을 pull하고 마지막 다섯 줄을 다시 붙여 넣으세요. 어느 쪽이든 바뀌기 전 복사본은 날짜가 붙은 백업에 따로 남습니다.

**설치하기 전에도 이름은 그대로 통합니다.** `/lit-pptx`라고 하거나 `lit`으로 발표자료를 부탁하면, 확장이라는 것과 위의 명령을 알려 줍니다. 설치 프로그램은 설치나 업그레이드가 끝나면 이 안내를 보여 주고 그 뒤 첫 Hermes 응답 끝에 한 번 더 보여 주며, `extensions check`가 프로필에서 같은 이름의 다른 복사본이나 영수증 없는 폴더를 찾으면 안내에 그 명령을 돌리는 줄이 붙습니다. 예전 버전에서 올렸다면 옛 영상, 발표자료, Word 스킬이 남긴 도구 캐시(캐시 폴더 아래 `lithermes/motion/`, `lithermes/office/`)와 그 스킬이 아직 들어 있는 업데이트 백업도 알려 주니, 그 확장을 설치하지 않는다면 지워도 됩니다.

## 빠른 시작

플러그인을 불러오도록 Hermes CLI나 gateway를 다시 시작한 뒤, 요청 앞에 `lit`을 붙여 작은 작업 하나를 맡겨 보세요.

```text
lit 외부 의존성 없이 HTML 파일 하나로 할 일 목록을 만들어줘. 추가·완료·삭제를 구현하고 확인한 내용과 다음 행동을 남겨줘.
```

1. 답변 첫 줄에 `🔥 **LIT IGNITED · <discipline>** 🔥`가 따로 나오고, 점 뒤에는 요청을 받은 경로가 적힙니다. 그냥 `lit`이면 `litwork`, 계획이면 `lit-plan`이에요. 이 줄은 작업이 시작됐다는 뜻이고, 잘 됐는지는 결과를 보고 판단하세요.
2. 작업이 끝나면 HTML 파일을 열어 각 동작을 직접 눌러 보고, Hermes에게 실제로 확인한 것과 아직 확인하지 못한 것을 나눠 달라고 하세요.
3. `/lit-handoff`를 입력하면 결과와 다음 할 일이 프로젝트의 `HANDOFF.md`에 남습니다.
4. 세션을 닫으면 작업도 멈추지만 이 파일이 있어 이어 갈 수 있습니다. 다음번에 같은 프로젝트에서 새 세션을 열고, 이어 가기 전에 인계 기록부터 읽어 달라고 하면 됩니다.

명령이 편하다면 `/lit <요청>`도 똑같이 동작합니다. Telegram은 명령 이름에 하이픈을 받지 않아서, Telegram gateway에서는 계획과 루프 명령이 `/lit_plan`, `/lit_loop`입니다.

## 워크플로 지도

터미널에서는 Hermes 플러그인이 패널이나 상태 표시줄 칸을 따로 더할 수 없어서(위의 Desktop 패널은 예외입니다), LitHermes는 지금 어디쯤인지를 답변 안에 보여 줍니다. 계획에 따라 작업하는 동안에는 답변마다 끝에 지도 한 줄이 붙습니다.

```text
🔥 LIT · lit-loop — 📝 plan ✓ › 🔨 WORK ▰▰▰▱▱▱▱ 3/7 › 🔍 · › 🏁 ·
```

| 지도 줄의 부분 | 뜻 |
| --- | --- |
| `LIT · lit-loop` | 워크플로 이름 |
| `plan ✓` · `WORK ▰▰▰▱▱▱▱ 3/7` · `🔍 ·` | 지나온 단계에는 체크가 붙고, 지금 단계는 대문자로 게이지와 끝낸 줄 수를 함께 보여 주며, 아직 닿지 않은 단계는 점으로 남습니다 |

LitHermes는 프로젝트에 저장된 계획, 실행 기록, litgoal 기준을 읽어 이 줄을 만들기 때문에, 모델이 단계마다 보고하지 않아도 따라옵니다. 저장된 것이 없는 단계는 빼고, 파일 이름이나 명령은 넣지 않습니다.

**Ignition 스킨.** Hermes CLI의 겉모습도 달라집니다. 이 스킨은 시작할 때 작은 노을 마크와 `LitHermes` 버전, `LIT ready`로 맞이하고, 끝낼 때 `stay lit`이라고 인사하며, 배너를 주황·라임·아이보리·남색으로 그립니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/screens/welcome-dark.webp" /><img src="./docs/assets/screens/welcome-light.webp" width="960" alt="demo — hermes라는 제목의 터미널 카드. ~/demo $ hermes와 잘라 낸 Hermes 배너를 뜻하는 점 줄 다음에 주황·아이보리·라임색 작은 LIT 마크, &quot;LitHermes&quot;와 &quot;LIT ready&quot; 줄, 다시 점 줄이 나옵니다. 그 아래에서 &quot;/exit&quot;를 입력하면 &quot;Shutting down… (finalizing session)&quot;에 이어 &quot;stay lit&quot;이 나옵니다." /></picture></p>

*Ignition 스킨을 고른 실제 Hermes 세션에서 얻은 출력입니다. 그림 속 줄 사이의 Hermes 배너, 팁, 경고는 잘랐습니다.*

- **스피너와 도우미.** Hermes가 일하는 동안 스피너는 `(🔥 lit)` 같은 불꽃 얼굴로 돌며 `lit-looping`, `verifying` 같은 짧은 말로 하는 일을 알려 주고, `/agents`를 입력하면 Hermes가 `delegate_task`로 보낸 도우미들을 볼 수 있습니다.
- **다른 스킨.** Ignition은 설치 중 HUD 색상 카드나 `install --hud ignition`으로 고릅니다. 다른 스킨은 `lithermes hud`로 볼 수 있고, 밝은 터미널에서는 `/skin lithermes-tokyonight-day`가 잘 읽힙니다.
- **벨.** 긴 작업 중에 자리를 비운다면 설치할 때 `--bell`을 붙이세요. 턴이 끝날 때 터미널 벨이 울리고, 붙이지 않으면 꺼져 있으며, 이미 정해 둔 `display.bell_on_complete` 값은 그대로 둡니다.
- **LIT 마크.** `lithermes install`, `doctor`, `--help`는 터미널 너비에 맞춘 큰 신스웨이브 LIT 마크와 그 아래 버전 줄로 시작합니다. 파이프, CI 로그, 에이전트의 도구 호출, UTF-8을 쓰지 않는 터미널에는 `LIT · hermes agent` 한 줄과 버전만 나옵니다. truecolor나 256색을 알리고 배경이 어둡거나 알 수 없는 터미널(기본 프로필이 밝은 Apple 터미널은 직접 켜기 전까지 막대 줄 그대로)의 클래식 CLI에서는 HUD 카드가 `🔥 LIT` 배지로 시작하는 테두리 카드로 나오고(명령을 gateway에서 실행하는 Hermes 0.23에서는 막대 줄 그대로입니다), 자리가 있으면 글 옆에 멈춘 노을 그림이 함께 나옵니다.
- **`hermes --tui`의 목표 카드.** 세션에 lit 목표가 있으면 입력창 아래에 테두리 카드가 놓입니다. 지금 단계, 목표, 어디까지 증명했는지, 다음 할 일을 보여 줍니다. Hermes가 알려 주면 지금 도는 도구, 함께 일하는 도우미, 쓰고 있는 스킬, 컨텍스트가 찬 정도도 나옵니다. 카드의 빈자리에는 작은 바다 위로 해가 집니다. 해와 바다는 작업이 도는 동안에만 움직이고, 사용자 차례가 되면 멈춥니다. 목표가 없으면 카드는 한 줄도 차지하지 않습니다. `lithermes hud card still`은 움직임을 멈추고 `lithermes hud card off`는 카드를 없앱니다. 배지 모양은 `lithermes hud caps round`나 `square`로 직접 정할 수 있습니다.
- **gateway.** gateway 메시지에는 CLI 스킨이 나오지 않습니다. [스킨, 마크, 영상](./docs/tour.ko.md).

## 자동 핸드오프

긴 세션은 모델의 컨텍스트 창을 채우고, Hermes가 대화를 압축하면 오래된 세부 내용은 사라집니다. 자동 핸드오프는 그 전에 모델이 핸드오프를 쓰게 하고, 그다음 `/compact`를 실행하면 세션의 나머지는 글로 남은 기록에서 출발합니다. 기본값이 꺼짐이고 기본 퍼센트도 따로 정해져 있지 않으니, 직접 고르면 됩니다.

| Hermes 세션에서 입력 | 일어나는 일 |
| --- | --- |
| `/lit-handoff auto on 60` | 기능을 켭니다. 60 자리에는 1에서 99 사이의 정수를 넣으면 되고, 답에는 앞으로 일어날 일과 고른 퍼센트를 Hermes가 스스로 압축하는 시점과 비교한 결과가 나옵니다 |
| `/lit-handoff auto status` | 이 세션의 최근 측정값을 보여 줍니다 |
| `/lit-handoff auto off` | 기능을 끄되 퍼센트는 다음을 위해 기억해 둡니다 |

고른 값은 Hermes 홈의 `~/.hermes/lithermes/auto-handoff.json`에 저장되어, 어느 프로젝트에서 작업하든 같은 설정을 씁니다.

이와 별도로, 짧은 저장은 따로 설정할 필요 없이 동작합니다. 턴이 끝날 때 컨텍스트가 40% 이상이면 LitHermes가 `.hermes/lithermes/handoff/auto-<session>.md`에 열린 계획과 지금 행, 목표 카드, 마지막 요청과 답을 직접 쓰고, Hermes가 압축한 뒤 다음 턴에 그 요약을 한 번 붙여 줍니다. 이 저장은 `/lit-handoff auto save off`(또는 `LITHERMES_HANDOFF_SAVE=0`)로 끕니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/handoff/auto-handoff-switch-dark.webp" /><img src="./docs/assets/handoff/auto-handoff-switch-light.webp" width="960" alt="demo — hermes라는 제목의 터미널 카드. &quot;/lit-handoff auto on 60&quot;에 &quot;Automatic handoff is ON at 60%. Once a model call passes 60% of the context window, your next message carries a request to write a handoff, and you then run /compact. It starts with your next message.&quot; 그리고 &quot;Hermes' own compaction point is about 64% of the window, above yours.&quot;라고 답합니다. &quot;/lit-handoff auto status&quot;를 입력하면 &quot;Automatic handoff: ON at 60% (percent from your saved setting)&quot;, &quot;Last reading in this session: 41% (164,000 of 400,000 tokens)&quot; 그리고 &quot;Hermes' own compaction point is about 64% of the window, above yours.&quot;가 나옵니다. 마지막으로 &quot;/lit-handoff auto off&quot;에는 &quot;Automatic handoff is off. Your last percent, 60%, is remembered for the next time you turn it on.&quot;라고 답합니다." /></picture></p>

모델 호출이 정한 퍼센트를 넘기면 다음 메시지에 핸드오프를 쓰라는 짧은 요청이 붙고, 모델은 `HANDOFF.md`를 저장하고 `Handoff saved. Run /compact now.` 한 줄로 알린 뒤 하던 일을 이어 갑니다. Hermes 플러그인은 압축을 시작할 수 없어서 `/compact`는 사용자가 실행합니다. 압축한 뒤에는 다음 메시지와 함께 그 핸드오프의 요약이 모델에게 다시 들어가고, 작업은 멈춘 곳에서 이어집니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/handoff/auto-handoff-turn-dark.webp" /><img src="./docs/assets/handoff/auto-handoff-turn-light.webp" width="960" alt="Hermes 세션이 열린 터미널. 직전 모델 호출이 창의 61%를 써서 정해 둔 60%를 넘긴 상태입니다. &quot;add the CSV export to the reports page&quot;라는 메시지에 &quot;Handoff saved. Run /compact now.&quot;라는 답이 오고 작업이 이어집니다. 사용자가 &quot;/compact&quot;를 입력하고, 압축 뒤 다음 메시지 &quot;carry on with the CSV export&quot;와 함께 핸드오프가 다시 들어옵니다." /></picture></p>

모든 세션에서 켜 두려면 Hermes가 실행되는 환경, 예를 들어 셸 프로필에 `LITHERMES_AUTO_HANDOFF=1`과 `LITHERMES_AUTO_HANDOFF_PERCENT=60`을 넣으세요. 이 값이 슬래시 명령보다 우선합니다. 퍼센트는 Hermes 자체 압축 시점보다 낮게 잡고, 그렇지 않으면 doctor가 경고해 줍니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/handoff/auto-handoff-shell-dark.webp" /><img src="./docs/assets/handoff/auto-handoff-shell-light.webp" width="960" alt="demo — zsh라는 제목의 터미널 카드. &quot;export LITHERMES_AUTO_HANDOFF=1 LITHERMES_AUTO_HANDOFF_PERCENT=60&quot; 다음에 &quot;hermes lithermes status | grep 'Automatic handoff'&quot;는 &quot;Automatic handoff: on at 60%&quot;를, &quot;hermes lithermes doctor | grep 'Automatic handoff'&quot;는 &quot;[OK] Automatic handoff: on at 60% (Hermes compacts at about 64% of the window)&quot;를 출력합니다." /></picture></p>

단계마다 누가 무엇을 하는지는 [자동 핸드오프](./docs/automatic-handoff.ko.md)에 정리해 두었습니다.

### 자리를 비울 때

긴 작업이 나를 기다릴 때 알려 주는 기능이 두 가지 있습니다.

- **단계가 멈추면 메시지.** 묻는 실행에서는 `/start-work` 실행이 보류된 단계마다 답 아래에 한 줄로 알려 줍니다. bounded run이 단계를 세워 두면 Hermes가 한 줄을 보냅니다. 어떤 실행의 어떤 단계인지, `lit approve`로 허용하고 `lit deny`로 거절한다는 내용입니다. 메시징 게이트웨이에서는 채팅으로, TUI나 Desktop에서는 알림으로 옵니다. 승인은 언제나 내가 직접 합니다. 둘 다 기본으로 켜져 있고 스위치 하나를 함께 씁니다. `/lit-loop ping off`(또는 `LITHERMES_PARK_PING=0`)면 둘 다 꺼지고, `/lit-loop ping on`이면 다시 켜집니다.
- **나중에 다시 보고.** `hermes lithermes followup --every "every 2h"`는 Hermes cron 작업을 출력만 합니다. 화면에 나온 `hermes cron create` 줄로 직접 추가하세요. 작업이 돌 때마다 LitHermes가 계획 행, bounded run, 멈춘 단계를 읽고, 바뀐 것이 있을 때만 보고를 한 번 보냅니다. 이 cron 세션은 읽기만 할 수 있습니다.

## 할 수 있는 일

LitHermes는 스킬 42개(코어 스킬 32개와 확장 스텁 10개)와 그 슬래시 명령, `goal_*` 작업 도구를 설치합니다. 평소에는 그중 몇 가지만 쓰게 되고 하나하나 한두 단어로 시작하며, 경로마다 자세한 설명은 [자주 쓰는 경로](./docs/skills.ko.md#자주-쓰는-경로)에 있습니다. `lit` 없이 한 요청에는 거의 손대지 않습니다. 다만 데이터로 그래프를 그려 달라거나 다이어그램을 만들어 달라는 요청이고 해당 확장이 프로필에 설치되어 있으면, LitHermes가 `lit-scientific-visualization`이나 `lit-diagram-drawer`를 권하는 짧은 메모를 붙이고, 쓸지 말지는 모델이 정합니다. 저절로 불러오는 스킬은 없습니다. 설치하지 않은 확장은 권하지 않으며, `lit`이나 그 슬래시 명령을 입력할 때만 설치 줄을 알려 줍니다.

| 이렇게 시작하면 | 얻는 것 |
| --- | --- |
| `lit 실패하는 로그인 테스트를 고쳐줘` | 기준마다 실패하는 테스트에서 통과, 실행 결과 확인까지 거친 변경과 확인한 내용 목록 |
| `lit plan 보고서 페이지에 CSV 내보내기 추가` | 코드는 그대로 둔 계획 파일. 끝에 완료를 판정할 테스트 명령 하나가 붙고, `yes`라고 답하면 작업을 시작하고, `yes goal`이라고 답하면 작업을 시작하면서 붙여 넣을 `/goal` 줄도 줍니다. `/start-work <방금 쓴 계획 파일>`을 직접 입력해도 같은 실행이 시작됩니다. 실행은 되돌릴 지점을 저장하고, 묻지 않고 한 줄씩 나아가며, 검사가 통과하면 스스로 닫힙니다. push처럼 내 대신 절대 하면 안 되는 단계는 건너뛰고 보고 하나에 모아 줍니다([실행 방식](#계획은-질문-없이-끝까지-실행됩니다), [자동 진행](./docs/guide.ko.md#start-work-자동-진행). BLOCKED: Hermes에는 코드 수정이 없는 턴을 이어 가게 하는 턴 종료 훅이 없어서, 열린 실행은 다음 메시지에서 이어 갑니다) |
| `lit review 이 브랜치의 변경 사항` | 계획 검토, 또는 리뷰어 다섯이 끝난 변경을 각자 읽고 찾은 문제부터 알려 주는 작업 검토. `/review-plan plans/<file>.md`는 읽기만 하는 계획 검토를 열고 `PASS`, `ITERATE`, `NEEDS-CONTEXT` 중 하나로 끝납니다 |
| `lit research 널리 쓰이는 CLI들은 오래된 설정 파일을 어떻게 옮길까?` | 주장마다 출처가 붙은 답. 로그인과 유료 벽 앞에서는 멈춥니다 |
| `humanizer 이 문단을 자연스러운 한국어로 다듬어줘: …` | 사실과 단서, 존댓말과 말투를 지키며 다듬은 한국어나 영어 문장. 파일은 그대로 둡니다 |
| `lit brainstorm <질문>` | 넓게 펼친 선택지와 장단점을 붙인 짧은 목록. 고른 것은 인터뷰나 `lit plan`으로 넘어갑니다 |
| `ultra-brainstorm <질문>` | 아이디어 자식을 몇 개 띄울지 비용과 함께 한 번 묻고, 싼 `delegate_task` 자식 수백 개를 돌려 판정한 상위 목록 |
| `lit team 마이그레이션을 나눠서 해줘` | 이 세션이 팀장이 되어 조각을 나눠 주고, 지켜보고, 합치고, 다시 확인한 뒤 한 번 보고합니다. 팀원은 커밋하지 않습니다 |
| `lit hijack https://example.com/post 내 lit-humanizer 스킬에` | 읽은 기법을 라이선스 확인 뒤 내 스킬로 다시 만들고, 같은 프롬프트로 차이를 증명합니다 |
| `lit adhd` | 최근 세션을 읽어 지금 할 일 하나와 칠 입력을 알려 주는 읽기 전용 여섯 줄 카드. `lit adhd recap`은 계획·실행·나를 기다리는 것을 한 장의 여정 지도로 그립니다 |

위의 모든 경로는 Telegram이나 Discord 같은 Hermes gateway에서도 동작해서, 책상에서 계획을 시작하고 휴대폰으로 확인할 수 있습니다. gateway는 다시 시작해야 새로 설치하거나 업데이트한 플러그인을 불러오고, 실행 중인 gateway가 마지막 설치보다 오래됐으면 `lithermes doctor`가 알려 줍니다.

[모든 경로](./docs/guide.ko.md#핵심-명령)와 [그림이 붙은 스킬 42개 전체](./docs/skills.ko.md).

### 스킬과 helper, 단독으로

프롬프트를 `lit`으로 시작하면 LitHermes가 문장을 읽고 맞는 스킬을 고르며 helper가 도움이 될지 정합니다. 스킬 일곱 개는 핵심 단계를 함께 싣고 있습니다. `debugging`, `refactor`, `review-work`, `litresearch`, `structural-search`, `lit-humanizer`, `lit-crucible`입니다. 그 단계가 곧바로 그 턴에 들어가므로 Hermes가 스킬 파일을 먼저 찾을 필요가 없습니다. Hermes는 고른 결과를 `Skills: debugging use | refactor skip: 구조를 바꿀 부분 없음`처럼 한 줄로 밝히고, 마지막 답에서 그 줄을 다시 보여 줍니다. 다른 스킬은 `skill_view`로 불러옵니다. 스킬을 직접 고르려면 `lit` 뒤에 적으세요. `lit +viz +review 결과 페이지 만들어 줘`처럼요(리드 스킬 곁에 최대 여덟 개).

helper는 일의 모양에 따라 다섯 단계 사다리로 붙습니다. `single`이 기본이라 서로 얽힌 수정과 작은 일은 Hermes가 직접 합니다. `explore`는 많은 파일을 읽는 일을 읽기만 하는 helper 하나에게 맡기고, 파일과 줄 번호의 짧은 목록을 받습니다. `parallel`은 서로 독립된 단위(이름을 댄 패키지, 서비스, 모듈)마다 helper를 하나씩 두고 각자 자기 git worktree에서 일하게 하며, Hermes가 결과를 합쳐 모든 테스트를 돌립니다. `fan-out`은 비슷한 항목이 수십 개일 때이며 시작하기 전에 한 줄로 먼저 묻습니다. `review`는 위험한 변경이 끝났다고 하기 전에 새 검토 helper 하나를 더하고, 시간은 5분 안팎, 가장 그럴듯한 실패부터 보게 합니다. `lit` 작업 프롬프트가 받는 `Route:` 줄이 Hermes에게 어느 단계인지 알려 줍니다.

**`lit` 없이는 아무 일도 일어나지 않습니다.** 그 말이 없는 프롬프트는 작업 흐름을 시작하지 않고, 스킬 단계를 싣지 않고, helper를 부르지 않습니다. 닿는 것은 세 가지뿐입니다. 이미 열린 실행은 보호 장치를 계속 켜 두고, 열린 목표는 게이트를 유지하며, 데이터 그래프나 다이어그램을 그려 달라는 평범한 요청에는 설치된 스킬과 "none"을 권하는 짧은 메모가 붙을 수 있습니다. Hermes 0.21보다 오래된 호스트에서는 불러올 수 있는 스킬을 나열한 한 줄도 더 붙습니다.

### 명령과 설정

설정은 명령 하나로 보고 바꿉니다. `hermes lithermes config`는 키마다 지금 값과 고를 수 있는 값을 보여 주고 아무것도 쓰지 않으며, `config <키> <값>`은 하나를 바꿉니다. 설치 프로그램의 `lithermes config`도 같은 파일을 읽고 씁니다. 키나 값이 틀리면 아무것도 바꾸지 않고 64로 끝납니다. 키는 `autonomy`, `receiptGate`, `verifyNudge`, `mark`, `look`, `glyphs`, `notice`, `autoHandoff`, `club`, `agentFile`, `autoUpdate`, `permissionMode`, `bell`, `attribution`(Hermes에 그런 설정이 없어 그렇다고만 알려 줍니다)이고, 각각의 뜻은 [안내서](./docs/guide.ko.md#핵심-명령)에 있습니다. 직접 정한 값은 삭제해도 남습니다.

| 명령 | 하는 일 |
| --- | --- |
| `hermes lithermes autonomy [zero-touch\|ask]` | 다음 계획 실행의 방식을 보여 주거나 정합니다 |
| `hermes lithermes restore <run id> [--exact]` | 계획 실행이 시작될 때의 모습으로 프로젝트를 되돌립니다 |
| `hermes lithermes why "<프롬프트>"` | 그 프롬프트가 받을 경로, 고른 규칙, 차선책, 스킬 계획을 보여 주고 아무것도 바꾸지 않습니다 |
| `hermes lithermes prune`, 또는 `lit prune` | Hermes가 세션마다 읽는 글(`AGENTS.md`, `.cursorrules`, `SOUL.md`, 메모리 파일)과 테스트나 린트가 더 잘 지킬 줄을 알려 주며, 파일은 바꾸지 않습니다 |
| `hermes lithermes sessions` | 이 프로젝트의 최근 7일 세션을 나열합니다 |
| `hermes lithermes evidence`, 또는 `/lit-evidence` | 기준과 근거, helper 레인, 게이트를 출력하고 아무것도 쓰지 않습니다 |
| `hermes lithermes start-work-next` | 가장 최근의 열린 계획을 이어 갈 줄을 출력합니다 |
| `hermes lithermes public-read <url>` | 쿠키 없이 공개 페이지 하나를 읽고 통과했는지, 왜 멈췄는지 알려 줍니다 |
| `hermes lithermes invite @id`, 또는 `lit invite @id` | 누가 초대했는지 이 컴퓨터에만 기록하고, 아무것도 보내지 않습니다 |
| `hermes lithermes agent-file project` | 이 프로젝트의 `AGENTS.md`에 LitHermes 블록을 씁니다. `config agentFile on`은 이미 있는 프로필 `SOUL.md`에 같은 일을 합니다 |
| `hermes lithermes workflow-check`, `workflow-stage <family> <stage>` | 이 Hermes에 네이티브 `/goal`, `delegate_task`, `pre_verify`가 있는지 알려 주고, 워크플로 지도의 한 줄을 옮깁니다(Hermes 세션 밖에서는 `--session <id>`를 붙이세요) |
| `lithermes update` | 지금 npm에 물어 최신 버전을 저장된 선택 그대로 설치합니다. `--dry-run`은 줄만 출력합니다 |
| `lithermes install --permission-mode safe\|balanced\|yolo` | 고른 값을 저장하고 그에 맞는 Hermes 줄(`hermes --yolo` 등)을 출력합니다. 모드는 Hermes가 실행마다 받습니다 |
| `lithermes path`, `lithermes run -- <인자>` | 설치된 플러그인 폴더를 출력하고, 인자를 그대로 넣어 `hermes`를 시작합니다 |
| `lithermes extensions prune-versions` | Hermes는 확장마다 설치본 하나만 둔다고 설명하고 `prune-backups`를 가리킵니다 |

## 작동 방식

LitHermes는 Python 플러그인입니다. Hermes가 플러그인을 불러오면 `register(ctx)`가 훅, 명령, 스킬, 작업 도구를 등록하고, 훅은 모델이나 도구를 호출하기 직전과 직후에 끼어듭니다. `goal_*` 도구는 목표와 그 목표를 위해 모은 확인 결과를 프로젝트 안의 로컬 기록에 적습니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/diagrams/lit-route.ko.dark.png" /><img src="./docs/assets/readme/diagrams/lit-route.ko.light.png" width="960" alt="lit 프롬프트나 /lit 명령은 경로를 고르는 단계(pre_llm_call과 등록된 명령)에 닿고, 여기서 litwork, lit-plan, lit-loop, start-work, review-work, litresearch 중 하나로 간다. 스킬은 goal_set, goal_add_criterion, goal_evidence로 목표 기록을 쓰고, post_tool_call은 터미널 명령마다 runs.jsonl에 서명된 실행 기록을 남기며, review-work는 delegate_task 검토자 다섯을 보낸다. pre_verify와 transform_llm_output이 게이트를 확인해 gate.json에 저장한다. 열려 있으면 완료가 남고, 닫혀 있으면 답변 끝에 LIT: not done과 이유가 붙는다. Hermes가 세션을 닫으면 on_session_finalize가 핸드오프 카드를 쓴다. 목표 기록은 모델을 부를 때마다 다시 읽힌다." /></picture></p>

그림은 요청 하나를 입력한 순간부터 경로를 고르는 단계, `goal_*` 도구, 게이트를 지나 프로젝트 안의 기록까지 따라갑니다. 상자와 훅 하나하나는 [작동 방식, 단계별로](./docs/how-it-works.ko.md)에서 짚어 봅니다.

### 같은 경로를 공정 플랜트로 그리면

같은 경로를 작은 공정 플랜트로 그려 보면, 위의 상자 그림에서는 잘 보이지 않던 것이 드러납니다. 일은 한 바퀴 돌고 다시 돕니다. 통과하지 못한 답변은 게이트가 열릴 때까지 `LIT: not done`이 되어 작업 유닛으로 돌아가고, 번호 붙은 줄이 무엇을 싣는지는 그림 속 스트림 표에 있습니다.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="./docs/assets/readme/schematic/lit-plant.ko.dark.png" /><source media="(prefers-reduced-motion: reduce)" srcset="./docs/assets/readme/schematic/lit-plant.ko.light.png" /><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/schematic/lit-plant-loop.ko.dark.webp" /><img src="./docs/assets/readme/schematic/lit-plant-loop.ko.light.webp" width="960" alt="Hermes Agent의 lit 워크플로를 그린 공정 흐름도로, 줄마다 흐름이 움직인다. lit 요청이 왼쪽으로 들어오면 pre_llm_call 라우터가 그냥 lit은 작업 유닛으로, lit plan은 계획 유닛으로 먼저 보낸다. 작업은 단이 다섯 개인 검토 칼럼과 삼방 밸브에 달린 게이트 분석계(pre_verify)를 지난다. 통과한 답변은 완료로 나가고, 통과하지 못한 답변은 LIT: not done이 되어 작업으로 돌아간다. post_tool_call의 실행 기록과 검토자 영수증은 기록 탱크 .hermes/lithermes/로 모이고, 탱크는 목표 요약을 라우터로 돌려보내며 핸드오프 카드를 다음 세션으로 보낸다. 스트림 표에는 일곱 줄이 각각 무엇을 싣는지 적혀 있다." /></picture></p>

플러그인은 요청이 어디로 갈지 정하고, 모델은 여전히 Hermes Agent가 돌립니다. 붙여 넣은 코드나 복사한 명령은 자료로만 읽고 지시로 따르지 않습니다. 스트림 하나하나는 [단계별 설명](./docs/how-it-works.ko.md#공정-플랜트)에서 따라갑니다.

## 요구 사항, 업데이트, 삭제

Hermes Agent 0.21.3 이상과 Node.js 18 이상, 그리고 Hermes 홈에 쓸 권한이 필요합니다. 영상, 발표자료, Word 파일을 만드는 스킬과 거기에 필요한 도구는 `wjgoarxiv-skills`로 옮겨 갔으니, LitHermes 자체에는 더 필요한 것이 없습니다. LitHermes가 내 컴퓨터에 자리 잡는 곳은 세 군데이고, 채워지는 때가 서로 다릅니다.

| 위치 | 들어 있는 것 | 언제 |
| --- | --- | --- |
| Hermes 홈 | 플러그인 폴더, `config.yaml`의 플러그인 설정(백업 뒤), 스킨, 설치 기록, 업데이트 캐시와 백업 | 설치 프로그램은 여기에만 씁니다 |
| 프로젝트 `.hermes/lithermes/` | 목표와 계획과 근거, 서명된 실행 기록, 핸드오프 카드 | 그 안에서 일을 시작할 때 |
| 프로필 `skills/` | 플러그인 옆에 복사해 둔 확장 | 업그레이드나 삭제가 건드리지 않습니다 |

**앱.** Hermes Desktop용 LitHermes가 따로 있지는 않습니다. 같은 플러그인이 거기서 돌며 위쪽 항목에서 설명한 목표 패널을 더합니다. 패널은 기준, helper 레인, 게이트를 보여 주고, 모양은 `look` 설정을 따릅니다. 카드 옵션을 고치는 화면은 없으므로 터미널에서 `hermes lithermes config`로 바꾸세요. 다음 세션부터 따라갑니다. 패널은 실제 앱에서 시험해 보지 못했으니 시험하지 않은 화면으로 보시기 바랍니다. 계획 실행 뒤의 되돌리기도 터미널 명령입니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/diagrams/install-map.ko.dark.png" /><img src="./docs/assets/readme/diagrams/install-map.ko.light.png" width="960" alt="lithermes install --yes --no-style은 Hermes 홈(~/.hermes 또는 $HERMES_HOME)에 plugins/lithermes/를 복사하고, config.yaml에서 플러그인을 켜고, skins/lithermes-*.yaml을 더하고, lithermes/에 설치 기록을 남긴다. skills/&lt;id&gt;에 복사한 확장은 건드리지 않는다. 플러그인은 일하면서 프로젝트에 .hermes/lithermes/를 쓰고, lit-plan은 plans/를, /lit-handoff는 HANDOFF.md를 쓴다. 자동 업데이트는 npm에 묻고, auto-update/&lt;id&gt;/backup/에 백업을 뜨고, install --yes --no-hud를 실행한 뒤 doctor --offline으로 점검한다. 통과하면 Hermes를 다시 시작하고, 실패하면 백업을 되돌린다." /></picture></p>

LitHermes는 그림 아래쪽 줄을 따라 스스로 최신 상태를 유지합니다. 터미널에서 `install`, `check`, `doctor`를 실행하거나 대화형 Hermes CLI 세션에서 첫 메시지를 보낼 때 더 새로운 안정 버전을 찾고, 있으면 플러그인과 설정을 백업한 뒤 설치하고 `doctor --offline`을 실행하며, 무엇이든 실패하면 백업을 되돌립니다. gateway와 전체 화면 TUI는 이 방식으로 업데이트되지 않고, 업데이트를 직접 설치하고 싶다면 `LITHERMES_NO_AUTO_UPDATE=1`을 설정하면 되며, 단계와 끄는 방법은 [업데이트](./docs/install.ko.md#업데이트)에 모두 적어 두었습니다.

**기록은 모두 내 컴퓨터에 남습니다.** LitHermes가 스스로 인터넷을 쓰는 일은 하나, npm에 새 버전이 있는지 묻는 것뿐이고, `LITHERMES_NO_UPDATE_CHECK=1`을 설정하면 끌 수 있으며 `--offline`을 붙이면 그 실행에서만 건너뜁니다. 프롬프트는 전과 같이 Hermes에 설정한 모델 제공자에게 갑니다. 알아 둘 점이 네 가지 있습니다.

- **실행 기록**은 플러그인이 어떤 명령이 그 종료 코드로 끝나는 것을 보았다는 사실만 보여 주고, 그 명령이 쓸모 있는 검증을 했는지는 알려 주지 않습니다.
- **테스트 감시**는 `/lit-accept-tests`가 쓰는 것으로, 개수를 프로젝트 안의 파일에 저장하므로 셸을 직접 쓸 수 있는 모델은 그 파일을 비울 수 있습니다.
- **이어 하기 제안**을 위해 새 세션은 같은 프로젝트에 있는 다른 세션의 목표 파일을 읽되, 이 설치가 Hermes 홈의 자체 키로 봉인한 목표만 대상으로 합니다. `LITHERMES_GOAL_RESUME=0`을 설정하면 끌 수 있습니다.
- **핸드오프 카드**는 Hermes가 세션을 닫을 때 써지므로, 마지막 메시지로부터 한참 뒤일 수 있습니다.

LitHermes가 쓰는 파일은 [개인정보와 로컬 기록](./docs/privacy.md)에 모두 나와 있고, 실행 서명, Desktop 창이 쓰는 읽기 전용 경로, 플러그인이 띄우는 프로세스, 플러그인이 읽는 Hermes 내부 항목, 설치 검사 경고는 [플러그인이 확인하고 읽고 시작하는 것](./docs/privacy.md#what-the-plugin-checks-reads-and-starts)에 정리해 두었습니다. 온라인에 접속하지 않고 설치 상태를 점검하거나 삭제하는 명령입니다.

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --offline
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes
```

오프라인 doctor에서 `loaded plugin`이 PARTIAL로 나오는 건, 오프라인으로는 Hermes가 어떤 플러그인을 불러왔는지 물어볼 수 없어서이니 정상입니다. 설치 프로그램이 Hermes 설치본에 호환성 수정을 했다면, 삭제할 때 `--rollback-patches`를 붙여 그 수정까지 되돌리세요. 스킬이 보이지 않거나, 이름이 겹치거나, import 오류가 나거나, 멈춘 설치가 잠금을 남겼을 때는 [문제가 생겼을 때](./docs/install.ko.md#문제가-생겼을-때)를 보세요.

## 더 알아보기

- [설치, 업데이트, 삭제](./docs/install.ko.md): 설치 옵션 전부, 업데이트가 움직이는 방식, 문제 해결과 한계
- [LitHermes 둘러보기](./docs/tour.ko.md): 처음 실행했을 때의 화면, 짧은 영상, Ignition 스킨, LIT 마크
- [스킬과 명령](./docs/skills.ko.md): 그림이 붙은 스킬 42개 전체, 명령 목록, 문서·영상·글 스킬이 만드는 결과물
- [자동 핸드오프](./docs/automatic-handoff.ko.md): 압축을 사이에 두고 작업을 넘기는 과정을 단계별로
- <a href="./docs/guide.ko.md"><img src="./docs/assets/readme/lucide-book-open.svg" width="16" alt="" /> 사용 안내</a>: 명령, 자연어 routing, bounded work, 모델, 스킨, 안전 모델 전체
- [Python 플러그인 계약](./packages/lithermes-installer/assets/lithermes-plugin/README.md) · [npm 패키지 안내](./packages/lithermes-installer/README_Ko-KR.md) · [변경 기록](./CHANGELOG.md) · [개인정보](./docs/privacy.md) · [이전 안내](./docs/migration.md)

## LitFamily

LitHermes는 같은 `lit` 작업 방식을 코딩 에이전트 일곱 곳에 옮긴 [LitFamily](https://github.com/wjgoarxiv/litfamily)의 하나입니다. 커버는 LITFAMILY 글자 아래에 노을빛으로 그린 LitHermes의 목표 카드를 보여 주고, 일곱 제품은 각자 자기 호스트에서 따로 돌아가니 쓰는 것 하나만 설치하면 됩니다. 커버는 브랜드 모션이고, 이 페이지 위쪽의 데모는 다시 그린 Hermes 화면에 LitHermes의 카드 출력을 담아 보여 줍니다.

새 세션에 프로젝트를 처음부터 다시 설명하는 수고를 LitHermes가 덜어 주었다면, 스타를 하나 눌러 주세요. 다른 Hermes 사용자가 이 저장소를 찾는 데 도움이 됩니다.

버그 제보와 풀 리퀘스트를 환영합니다. [기여 안내](./CONTRIBUTING.md)부터 읽어 주시고, [보안](./SECURITY.md), [행동 강령](./CODE_OF_CONDUCT.md), [지원](./SUPPORT.md)도 참고하세요. LitHermes와 LitFamily의 이름과 로고는 [상표 정책](./TRADEMARK.md)을 따르고 MIT License에는 들어가지 않으며, 포크는 자기 이름을 달고 얼마든지 만들어도 됩니다.

<a href="./LICENSE"><img src="./docs/assets/readme/lucide-shield-check.svg" width="16" alt="" /> MIT License</a>
