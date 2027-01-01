# LitHermes 레퍼런스

[← README로 돌아가기](../README_Ko-KR.md) · [English](./reference.md)

[README](../README_Ko-KR.md)에서 짧게 줄인 내용을 이 문서에 모두 모았습니다. 명령 하나하나의 자세한 설명은 [운영 안내](./guide.ko.md)에, 처음 실행할 때의 화면은 [둘러보기](./tour.ko.md)에 있습니다.

## 차례

- [왜 LitHermes인가요](#왜-lithermes인가요)
- ["끝"을 받쳐 주는 것](#끝을-받쳐-주는-것)
- [시작하는 방법](#시작하는-방법)
- [화면 더 보기](#화면-더-보기)
- [계획은 질문 없이 끝까지 실행됩니다](#계획은-질문-없이-끝까지-실행됩니다)
- [자리를 비울 때](#자리를-비울-때)
- [할 수 있는 일](#할-수-있는-일)
- [스킬과 helper, 단독으로](#스킬과-helper-단독으로)
- [명령과 설정](#명령과-설정)
- [워크플로 지도](#워크플로-지도)
- [터미널에서 보이는 모습](#터미널에서-보이는-모습)
- [Hermes Desktop에서](#hermes-desktop에서)
- [설치되는 자리](#설치되는-자리)
- [내 컴퓨터에 남는 기록](#내-컴퓨터에-남는-기록)

## 왜 LitHermes인가요

Hermes Agent는 눈앞의 일은 잘 해내지만, 일이 한자리에서 끝나지 않으면 곤란해집니다. 대화는 압축되고, 터미널은 닫히거나 gateway가 다시 시작되고, 다음에 앉으면 무엇을 정했는지, 무엇을 정말 확인했는지, 어디까지 하다 말았는지부터 되짚어야 하죠. 게다가 "다 됐습니다"가 모델의 말뿐인 경우도 많습니다.

LitHermes는 세션마다 따라갈 순서를 주고 그 기록을 남기며, 큰 변경은 `lit plan`으로 계획을 먼저 세워 승인한 뒤에 고칩니다. 목표와 계획과 근거가 디스크에 남으니 새 세션은 그 기록을 읽고 바로 이어 갑니다. 모델과 도구, 로그인은 여전히 Hermes가 맡고, LitHermes는 그 위에 일하는 방식을 더합니다.

결과를 믿고 쓸 수 있어야 하는 일에 이미 Hermes를 쓰는 분께 맞습니다. 테스트를 계속 통과해야 하는 코드, 다른 사람에게 건넬 보고서와 발표자료, 출처가 필요한 조사 같은 일이요. 한자리에서 끝나지 않는 일, 책상에서 시작해 나중에 휴대폰으로 gateway를 통해 확인하는 일에서 특히 도움이 됩니다.

## "끝"을 받쳐 주는 것

받쳐 주는 장치는 네 가지입니다. 앞의 셋은 여기에 있고, 네 번째인 데스크톱 앱의 패널은 [Hermes Desktop에서](#hermes-desktop에서)에 있습니다.

- **받아 낸 "끝".** 목표의 확인 항목이 아직 열려 있는데 답변이 끝났다고 하면 답변 끝에 `⛔ LIT: not done — <이유>` 한 줄이 붙고, 목표는 닫히지 않습니다. 목표를 열지도 않고 스스로 돌린 확인도 통과하지 않은 `lit` 세션이 끝났다고 말해도 같은 줄이 붙습니다.
- **믿을 수 있는 테스트.** 플러그인이 테스트 명령이 종료 코드 0으로 끝나는 것을 직접 보고 서명한 영수증이 있어야 통과로 칩니다. 그 뒤에 코드를 고치면 테스트를 다시 돌릴 때까지 영수증은 오래된 것으로 표시됩니다. 테스트를 지우거나 단언을 빼거나 skip을 달면, 내가 직접 `/lit-accept-tests <이유>`로 받아들이기 전까지 목표는 닫힌 채로 남고, 모델에게는 이를 풀 방법이 없습니다.
- **내일을 위한 메모.** 목표가 있던 세션이 닫히면 `.hermes/lithermes/handoff/`에 핸드오프 카드가 만들어집니다. 같은 프로젝트의 다음 세션이 끝나지 않은 목표를 알려 주고, `lit`만 입력하면 그 목표를 이어받습니다.

## 시작하는 방법

**간단하게.** 평소처럼 요청을 쓰고 앞이나 끝에 `lit`을 붙이세요. Hermes가 목표를 정하고, 실패하는 테스트를 쓰고, 코드를 고친 뒤 결과를 확인하고, 무엇을 확인했는지 알려 줍니다. `lit`은 앞에 붙이든 끝에 붙이든 똑같이 동작합니다. 끝에 붙이면 그 앞의 말이 목표가 되므로, 테스트 명령이 있는 프로젝트에서는 `로그인 버튼 고쳐줘 lit`도 `lit 로그인 버튼 고쳐줘`와 똑같이 목표 질문을 받습니다. `lit-loop`과 `litwork`도 끝에 붙일 수 있고, `lit continue`만 쓰면 새 목표를 묻지 않고 하던 일을 이어 갑니다. `lit` 없는 요청은 그대로 둡니다([그래도 적용되는 것](#스킬과-helper-단독으로)). 대부분의 일은 이것으로 충분합니다.

```text
src/dates.py의 날짜 파싱 버그 고쳐줘 lit
```

**본격적으로.** 큰 작업은 한 단계씩 밟아 갑니다. 앞 단계의 결과를 다음 단계가 이어받고, 필요 없는 단계는 건너뛰어도 됩니다.

| 단계 | 입력 | 하는 일 |
| --- | --- | --- |
| 1. 넓게 보기 | `lit brainstorm <질문>` | 선택지를 넓게 펼친 뒤 장단점과 함께 몇 개로 추립니다 |
| 2. 구체화 | `/deep-interview <아이디어>` | 만들 수 있을 만큼 목표가 분명해질 때까지 Hermes가 묻습니다 |
| 3. 계획 | `lit-crucible <접근법>` 또는 `lit plan <작업>`, 그다음 `/review-plan <계획 파일>` | crucible은 접근법의 약점부터 찌르고 살아남은 것을 계획으로 넘깁니다. 저장된 계획에 `lit crucible`을 쓰면 실패할 만한 이유를 알려 주고, 진행 중인 작업에는 계속·고침·멈춤 중 하나로 답합니다. `lit plan`은 코드는 건드리지 않고 계획 파일을 씁니다. `/review-plan`은 만들기 전에 그 계획을 검토합니다 |
| 4. 실행 | `/start-work <계획 파일>` 또는 `/lit-loop <작업>` | 테스트와 확인을 거치며 작업합니다 |
| 5. 검토 | `/review-work` | 검토자 다섯이 변경을 따로 읽고, 찾은 문제부터 말합니다 |
| 6. 넘겨주기 | `/lit-handoff` | 결과와 다음 할 일을 프로젝트의 `HANDOFF.md`에 남깁니다 |

### 첫 작업을 한 단계씩

플러그인을 불러오도록 Hermes CLI나 gateway를 다시 시작한 뒤, 요청 앞에 `lit`을 붙여 작은 작업 하나를 맡겨 보세요.

```text
lit 외부 의존성 없이 HTML 파일 하나로 할 일 목록을 만들어줘. 추가·완료·삭제를 구현하고 확인한 내용과 다음 행동을 남겨줘.
```

1. 답변 첫 줄에 `🔥 **LIT IGNITED · <discipline>** 🔥`가 따로 나오고, 점 뒤에는 요청을 받은 경로가 적힙니다. 그냥 `lit`이면 `litwork`, 계획이면 `lit-plan`이에요. 이 줄은 작업이 시작됐다는 뜻이고, 잘 됐는지는 결과를 보고 판단하세요.
2. 작업이 끝나면 HTML 파일을 열어 각 동작을 직접 눌러 보고, Hermes에게 실제로 확인한 것과 아직 확인하지 못한 것을 나눠 달라고 하세요.
3. `/lit-handoff`를 입력하면 결과와 다음 할 일이 프로젝트의 `HANDOFF.md`에 남습니다.
4. 세션을 닫으면 작업도 멈추지만 이 파일이 있어 이어 갈 수 있습니다. 다음번에 같은 프로젝트에서 새 세션을 열고, 이어 가기 전에 인계 기록부터 읽어 달라고 하면 됩니다.

명령이 편하다면 `/lit <요청>`도 똑같이 동작합니다. Telegram은 명령 이름에 하이픈을 받지 않아서, Telegram gateway에서는 계획과 루프 명령이 `/lit_plan`, `/lit_loop`입니다.

## 화면 더 보기

LitHermes가 보여 주는 것은 일 그 자체입니다. 상태가 눈에 보이는 목표, 왜 닫혀 있는지 말해 주는 게이트, 그리고 내 답을 기다리는 짧은 목록이요. 아래 그림은 모두 LitHermes의 코드가 직접 그린 것이고, 임시 Hermes 홈에서 돌리거나 예시 자료를 넣어 얻었습니다. README 맨 위의 커버는 브랜드 모션이고, 같은 문서의 영상은 다시 그린 Hermes 화면에 LitHermes의 카드 출력을 담은 것입니다.

### 설치는 질문부터

설치 프로그램은 카드를 하나씩 보여 주며 묻고, 카드마다 기본값을 둡니다. 모델 경로를 확인하기 전에는 아무것도 쓰지 않고, 마지막에는 무엇을 설정했고 이 호스트에서 무엇을 쓸 수 없는지 영수증으로 알려 줍니다.

<table>
<tr><td width="50%" valign="top"><img src="./assets/showcase/install-lead.webp" width="400" alt="LIT 노을 마크 아래, 설치 프로그램의 Lead model 카드가 뜬 터미널. gpt-6.3-astra xhigh가 기본값으로 표시되어 있습니다." /><br /><b>쓰기 전에 먼저 묻는 설치 프로그램</b><br /><sub>기본값이 표시된 Lead model 카드. 새로 설치하면 <code>gpt-6.3-astra</code> <code>xhigh</code>가 기본값으로 표시되어 앞섭니다.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/install-receipt.webp" width="400" alt="설치 영수증 카드가 뜬 터미널: 플러그인 경로, 모델 설정 갱신, 경로, 호스트가 제공하지 않는 설정, 다시 시작 단계." /><br /><b>마지막에 남는 영수증</b><br /><sub>설치한 것, 이 호스트에서 쓸 수 없는 것, 남은 단계 하나.</sub></td></tr>
</table>

### 목표를 정직하게

LitHermes의 목표에는 기준이 있고, 기준마다 서명된 테스트 실행이 붙어야 "완료"가 됩니다. 카드는 이를 클래식 CLI와 Ink TUI에서 보여 주고, 게이트가 바뀌면 토스트가 따라옵니다.

<table>
<tr><td width="50%" valign="top"><img src="./assets/showcase/card-working.webp" width="400" alt="세 기준 중 두 개가 증명된 목표 카드. 서명된 실행 R001과 게이트가 기다리는 다음 일이 보입니다." /><br /><b>목표 카드</b><br /><sub><code>/lit-loop</code>의 응답 아래에 뜹니다: 단계 지도, 증명 2/3, 실행 R001, 게이트가 기다리는 것.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/card-stale.webp" width="400" alt="파일이 바뀐 뒤의 목표 카드: 실행 R001이 stale로 표시되고 다음 단계가 src/parse.mjs를 가리킵니다." /><br /><b>실행이 낡으면</b><br /><sub>실행 뒤에 소스 파일이 바뀌어, 다시 실행할 때까지 게이트가 닫혀 있습니다.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./assets/showcase/card-done.webp" width="400" alt="완료된 목표 카드: 세 기준 모두 증명, 실행 R002 통과, 게이트 열림." /><br /><b>완료는 게이트가 열린 것</b><br /><sub>세 기준 모두, 나중 실행은 통과.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/tui-working.webp" width="400" alt="Ink TUI의 같은 목표: 보조 레인 세 개, 불러온 스킬, 컨텍스트 사용량, 브랜치." /><br /><b>Ink TUI의 같은 목표</b><br /><sub>호출 수가 붙은 보조 레인, 불러온 스킬, 컨텍스트 사용량, 브랜치.</sub></td></tr>
<tr><td colspan="2" valign="top"><img src="./assets/showcase/toasts.webp" width="820" alt="게이트 토스트 하나의 세 모습: 다음 단계와 함께 닫힘, 실행이 낡아 닫힘, 열림." /><br /><b>게이트 토스트 하나의 세 모습</b><br /><sub>다음 단계와 함께 닫힘, 낡은 실행 때문에 닫힘, 그리고 열림. Ink TUI와 Desktop에서는 제자리에서 바뀌고, 클래식 CLI는 바뀔 때마다 한 줄씩 찍습니다.</sub></td></tr>
</table>

### 쉬었다 돌아오면

`lit now`를 입력하세요. 하던 일이 있는 세션이면 무엇이 끝났고 무엇이 돌아가는지, 지금 내가 할 일은 무엇인지 알려 주고, 돌아가던 일은 그대로 이어집니다. 새 세션이면 아래 카드를 보여 줍니다. "현재 상황은?"이나 "내가 뭐하면 돼?"만 보내도 `lit` 없이 같은 답이 나옵니다.

`lit adhd`는 이름만 다른 같은 명령입니다. 카드는 Hermes 세션과 계획, git 기록을 읽어 여섯 줄로 답합니다. 답변받던 언어로 나오고, `--en`을 붙이거나 "영어로"라고 쓰면 영어로 나옵니다. `lit now 자세히`(또는 `lit now detail`)는 어느 세션에서나 전체 보드를 열고, `lit now` 뒤에 `--here`, `--since 7d`, `--max 5`를 붙이면 어느 세션에서나 카드가 열립니다.

<table>
<tr><td width="50%" valign="top"><img src="./assets/showcase/adhd-verdict-ko.webp" width="400" alt="lit adhd 입력과 한국어 판정 카드: 지금 할 일 하나, 입력할 것, 이유, 다음에 기다리는 것." /><br /><b>lit adhd</b><br /><sub>지금 할 일 하나, 입력할 것, 그 이유, 그 뒤에 기다리는 것.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/adhd-verdict-en.webp" width="400" alt="lit adhd --en 입력과 같은 판정 카드의 영어판." /><br /><b>lit adhd --en</b><br /><sub>--en을 붙이면 같은 카드가 영어로 나옵니다.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./assets/showcase/adhd-board.webp" width="400" alt="lit adhd detail --en 입력과 영어 보드가 뜬 터미널: 지금 할 일, 한눈에 보기, 마일스톤, 최근 끝낸 일, 남은 일, 잊지 말 것, 로드맵." /><br /><b>lit adhd detail --en</b><br /><sub>마일스톤, 남은 일, 잊지 말 것, 계획 게이지.</sub></td><td width="50%" valign="top"></td></tr>
</table>

## 계획은 질문 없이 끝까지 실행됩니다

`/start-work <계획 파일>`은 계획을 한 줄씩 실행하며 도중에 아무것도 묻지 않습니다. `lit plan`이 끝에 던지는 질문에 `yes`나 `go`로 답해도 같습니다. 첫 줄을 시작하기 전에 LitHermes가 프로젝트를 비공개 저장소 `.hermes/lithermes/snapshots.git`에 복사해 두고, 내 git은 건드리지 않습니다. 복사에서는 `.git`, `node_modules`, `.env*`, `*.pem`, `*.key`, `id_*`와 5 MB가 넘는 파일을 뺍니다. 500 MB나 파일 5만 개를 넘는 프로젝트에서는 가장 큰 폴더를 빼고 나머지를 저장하며, 시작 안내와 마지막 보고에 뺀 폴더를 적습니다. 그 안에서 바꾼 것이나 지운 것은 되돌릴 수 없고, 실행은 그런 폴더를 통째로 지우는 명령을 거절합니다. 마지막 다섯 번의 실행만 남깁니다. 그 뒤 실행은 로컬 단계를 모두 스스로 하고 짧은 목록만 거절합니다. push, 태그, 배포, 버전 올리기, 릴리스, 기록을 고쳐 쓰는 git 명령, 계획의 `Run charter:` 줄 밖의 커밋, 비밀과 설정 파일, `.git`과 LitHermes 자체 상태 폴더와 프로젝트 밖에 쓰기, 내려받은 것을 바로 셸에 넘기기, `sudo`입니다. 거절한 단계는 보류하지 않고 아무에게도 묻지 않습니다. 실행이 닫힐 때 보고 하나에 끝낸 행, `BLOCKED:`나 `IMPOSSIBLE:`로 표시된 행, 건너뛴 단계(직접 실행해 볼 수 있는 명령으로), 되돌리는 방법이 함께 나옵니다.

**되돌리기.** 되돌리는 명령은 프로젝트 폴더에서 실행하는 `hermes lithermes restore <run id>`이고, 보고에 실제 id가 찍혀 있습니다. 저장해 둔 파일을 다시 쓰고, 그 뒤에 고친 파일 위에도 씁니다. 실행이 만든 파일은 그대로 둡니다. `--exact`를 붙이면 그 파일도 거둬들입니다. 잃는 것은 없습니다. 덮어쓰거나 거둬들이는 것은 먼저 `.hermes/lithermes/restored-over/`로 옮기고 답에 그 폴더를 적습니다. 비밀 파일은 처음부터 저장하지 않았으니 되돌리기도 건드리지 않습니다.

**바꾸는 법.** 직접 시작한 실행은 기본이 질문 없는 실행입니다. `hermes lithermes config autonomy ask`로 바꾸면 내 실행도 묻는 방식이 되고, `config autonomy zero-touch`로 기본값을 되돌리며, `hermes lithermes autonomy`는 지금 적용되는 쪽을 보여 줍니다. 값은 Hermes 홈의 `lithermes/config.json`에 저장되고, 한 셸에서는 `LITHERMES_AUTONOMY`가 우선하며, 바꾼 값은 다음 실행부터 적용됩니다. git이 없어 복사할 수 없으면 실행은 그 사실을 한 번 알리고 예전처럼 묻는 방식으로 진행합니다.

**묻는 실행.** `ask`에서는 실행의 허락 범위 밖 호출을 실행하지 않고 보류하며, 실행은 할 수 있는 행을 계속합니다. 끝나면 보류된 명령을 전체 그대로 보여 주는 목록 하나가 나옵니다. 되돌릴 수 있는 로컬 단계는 `[B]`, 나머지는 `[X]`입니다. 답은 프롬프트 전체로 합니다. `lit approve`는 `[B]` 단계를, `lit approve x`는 `[X]` 단계를 실행하고, `lit deny`는 목록을 비우고, `lit skip-row [N]`은 나를 기다리는 행을 건너뜀으로 표시합니다. 범위를 정한 `/lit-loop` 실행은 언제나 이렇게 묻고, `/lit-loop ping on`을 켜면 보류된 단계마다 메시지가 하나씩 옵니다. 아래 그림 중 처음 세 개는 묻는 실행이고, 마지막은 질문 없는 실행의 종료 보고서입니다.

두 방식 모두 비밀과 Hermes 설정은 거절하고 보류하지 않으며, `pause`(또는 `lit pause`)는 진행을 멈추고 `continue`(또는 `lit resume`)는 다시 시작하고 `lit cancel`은 실행을 끝냅니다. `lit`이나 슬래시 명령을 입력하지 않으면 아무것도 시작되지 않습니다.

<table>
<tr><td width="50%" valign="top"><img src="./assets/showcase/park-ping.webp" width="400" alt="보류된 쓰기를 알리는 gateway 메시지. lit approve, lit deny, lit cancel이라는 답이 적혀 있습니다." /><br /><b>보류된 단계가 알려 옵니다</b><br /><sub><code>/lit-loop ping on</code>을 켜 두면: 보류된 단계마다 메시지 하나, 무엇이 기다리는지와 입력할 말.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/ap-inbox.webp" width="400" alt="실행 끝의 목록: 릴리스 단계는 X, 로컬 단계는 B로, 각각 전체 명령과 다섯 가지 답이 적혀 있습니다." /><br /><b>실행 끝의 목록</b><br /><sub><code>/start-work</code> 실행: 릴리스 단계는 [X], 로컬 단계 두 개는 [B]로, 각각 전체가 보이고 정리할 답이 붙어 있습니다.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./assets/showcase/ap-approve.webp" width="400" alt="lit approve가 B 단계 두 개를 실행하고 X 단계 세 개를 다시 나열합니다." /><br /><b>lit approve</b><br /><sub>[B] 단계 두 개를 실행하고 [X] 릴리스 단계를 다시 나열합니다.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/ap-end-report.webp" width="400" alt="질문 없는 실행의 종료 보고서입니다. 끝난 행, 막힌 행, 직접 실행하라고 넘긴 거부된 단계, 되돌리는 명령이 보입니다." /><br /><b>질문 없는 실행의 종료 보고서</b><br /><sub>답을 기다리는 것은 없습니다. 끝난 행, 막힌 행, 직접 실행할 단계 목록, 되돌리는 방법이 함께 나옵니다.</sub></td></tr>
</table>

## 자리를 비울 때

긴 작업이 나를 기다릴 때 알려 주는 기능이 두 가지 있습니다.

- **단계가 멈추면 메시지.** 묻는 실행에서는 `/start-work` 실행이 보류된 단계마다 답 아래에 한 줄로 알려 줍니다. bounded run이 단계를 세워 두면 Hermes가 한 줄을 보냅니다. 어떤 실행의 어떤 단계인지, `lit approve`로 허용하고 `lit deny`로 거절한다는 내용입니다. 메시징 게이트웨이에서는 채팅으로, TUI나 Desktop에서는 알림으로 옵니다. 승인은 언제나 내가 직접 합니다. 둘 다 기본으로 켜져 있고 스위치 하나를 함께 씁니다. `/lit-loop ping off`(또는 `LITHERMES_PARK_PING=0`)면 둘 다 꺼지고, `/lit-loop ping on`이면 다시 켜집니다.
- **나중에 다시 보고.** `hermes lithermes followup --every "every 2h"`는 Hermes cron 작업을 출력만 합니다. 화면에 나온 `hermes cron create` 줄로 직접 추가하세요. 작업이 돌 때마다 LitHermes가 계획 행, bounded run, 멈춘 단계를 읽고, 바뀐 것이 있을 때만 보고를 한 번 보냅니다. 이 cron 세션은 읽기만 할 수 있습니다.

## 할 수 있는 일

LitHermes는 스킬 42개(코어 스킬 32개와 확장 스텁 10개)와 그 슬래시 명령, `goal_*` 작업 도구를 설치합니다. 평소에는 그중 몇 가지만 쓰게 되고 하나하나 한두 단어로 시작하며, 경로마다 자세한 설명은 [자주 쓰는 경로](./skills.ko.md#자주-쓰는-경로)에 있습니다. `lit` 없이 한 요청에는 거의 손대지 않습니다. 다만 데이터로 그래프를 그려 달라거나 다이어그램을 만들어 달라는 요청이고 해당 확장이 프로필에 설치되어 있으면, LitHermes가 `lit-scientific-visualization`이나 `lit-diagram-drawer`를 권하는 짧은 메모를 붙이고, 쓸지 말지는 모델이 정합니다. 저절로 불러오는 스킬은 없습니다. 설치하지 않은 확장은 이때 권하지 않습니다. `lit`을 붙여 부탁하거나 그 슬래시 명령을 입력하면 Hermes가 설치할지 한 번 묻습니다.

| 이렇게 시작하면 | 얻는 것 |
| --- | --- |
| `lit 실패하는 로그인 테스트를 고쳐줘` | 기준마다 실패하는 테스트에서 통과, 실행 결과 확인까지 거친 변경과 확인한 내용 목록 |
| `lit plan 보고서 페이지에 CSV 내보내기 추가` | 코드는 그대로 둔 계획 파일. 끝에 완료를 판정할 테스트 명령 하나가 붙고, `yes`라고 답하면 작업을 시작하고, `yes goal`이라고 답하면 작업을 시작하면서 붙여 넣을 `/goal` 줄도 줍니다. `/start-work <방금 쓴 계획 파일>`을 직접 입력해도 같은 실행이 시작됩니다. 실행은 되돌릴 지점을 저장하고, 묻지 않고 한 줄씩 나아가며, 검사가 통과하면 스스로 닫힙니다. push처럼 내 대신 절대 하면 안 되는 단계는 건너뛰고 보고 하나에 모아 줍니다([실행 방식](#계획은-질문-없이-끝까지-실행됩니다), [자동 진행](./guide.ko.md#start-work-자동-진행). BLOCKED: Hermes에는 코드 수정이 없는 턴을 이어 가게 하는 턴 종료 훅이 없어서, 열린 실행은 다음 메시지에서 이어 갑니다) |
| `lit review 이 브랜치의 변경 사항` | 계획 검토, 또는 리뷰어 다섯이 끝난 변경을 각자 읽고 찾은 문제부터 알려 주는 작업 검토. `/review-plan plans/<file>.md`는 읽기만 하는 계획 검토를 열고 `PASS`, `ITERATE`, `NEEDS-CONTEXT` 중 하나로 끝납니다 |
| `lit research 널리 쓰이는 CLI들은 오래된 설정 파일을 어떻게 옮길까?` | 주장마다 출처가 붙은 답. 로그인과 유료 벽 앞에서는 멈춥니다 |
| `humanizer 이 문단을 자연스러운 한국어로 다듬어줘: …` | 사실과 단서, 존댓말과 말투를 지키며 다듬은 한국어나 영어 문장. 파일은 그대로 둡니다 |
| `lit brainstorm <질문>` | 넓게 펼친 선택지와 장단점을 붙인 짧은 목록. 고른 것은 인터뷰나 `lit plan`으로 넘어갑니다 |
| `ultra-brainstorm <질문>` | 아이디어 자식을 몇 개 띄울지 비용과 함께 한 번 묻고, 싼 `delegate_task` 자식 수백 개를 돌려 판정한 상위 목록 |
| `lit team 마이그레이션을 나눠서 해줘` | 이 세션이 팀장이 되어 조각을 나눠 주고, 지켜보고, 합치고, 다시 확인한 뒤 한 번 보고합니다. 팀원은 커밋하지 않습니다 |
| `lit hijack https://example.com/post 내 lit-humanizer 스킬에` | 읽은 기법을 라이선스 확인 뒤 내 스킬로 다시 만들고, 같은 프롬프트로 차이를 증명합니다 |
| `lit now` | 이 세션의 지금 상황과 내가 할 일(없을 수도 있습니다). 새 세션에서는 최근 세션들을 읽어 보여 주는 읽기 전용 여섯 줄 카드. `lit adhd`도 같습니다 |
| `lit now 자세히` | 전체 보드: 끝난 일, 남은 일, 계획별 진행, 잊지 말 것 |

위의 모든 경로는 Telegram이나 Discord 같은 Hermes gateway에서도 동작해서, 책상에서 계획을 시작하고 휴대폰으로 확인할 수 있습니다. gateway는 다시 시작해야 새로 설치하거나 업데이트한 플러그인을 불러오고, 실행 중인 gateway가 마지막 설치보다 오래됐으면 `lithermes doctor`가 알려 줍니다.

[모든 경로](./guide.ko.md#핵심-명령)와 [그림이 붙은 스킬 42개 전체](./skills.ko.md).

## 스킬과 helper, 단독으로

프롬프트를 `lit`으로 시작하면 LitHermes가 문장을 읽고 맞는 스킬을 고르며 helper가 도움이 될지 정합니다. 스킬 일곱 개는 핵심 단계를 함께 싣고 있습니다. `debugging`, `refactor`, `review-work`, `litresearch`, `structural-search`, `lit-humanizer`, `lit-crucible`입니다. 그 단계가 곧바로 그 턴에 들어가므로 Hermes가 스킬 파일을 먼저 찾을 필요가 없습니다. Hermes는 고른 결과를 `Skills: debugging use | refactor skip: 구조를 바꿀 부분 없음`처럼 한 줄로 밝히고, 마지막 답에서 그 줄을 다시 보여 줍니다. 다른 스킬은 `skill_view`로 불러옵니다. 스킬을 직접 고르려면 `lit` 뒤에 적으세요. `lit +viz +review 결과 페이지 만들어 줘`처럼요(리드 스킬 곁에 최대 여덟 개).

helper는 일의 모양에 따라 다섯 단계 사다리로 붙습니다. `single`이 기본이라 서로 얽힌 수정과 작은 일은 Hermes가 직접 합니다. `explore`는 많은 파일을 읽는 일을 읽기만 하는 helper 하나에게 맡기고, 파일과 줄 번호의 짧은 목록을 받습니다. `parallel`은 서로 독립된 단위(이름을 댄 패키지, 서비스, 모듈)마다 helper를 하나씩 두고 각자 자기 git worktree에서 일하게 하며, Hermes가 결과를 합쳐 모든 테스트를 돌립니다. `fan-out`은 비슷한 항목이 수십 개일 때이며 시작하기 전에 한 줄로 먼저 묻습니다. `review`는 위험한 변경이 끝났다고 하기 전에 새 검토 helper 하나를 더하고, 시간은 5분 안팎, 가장 그럴듯한 실패부터 보게 합니다. `lit` 작업 프롬프트가 받는 `Route:` 줄이 Hermes에게 어느 단계인지 알려 줍니다.

**`lit` 없이는 아무 일도 일어나지 않습니다.** 그 말이 없는 프롬프트는 작업 흐름을 시작하지 않고, 스킬 단계를 싣지 않고, helper를 부르지 않습니다. 닿는 것은 세 가지뿐입니다. 이미 열린 실행은 보호 장치를 계속 켜 두고, 열린 목표는 게이트를 유지하며, 데이터 그래프나 다이어그램을 그려 달라는 평범한 요청에는 설치된 스킬과 "none"을 권하는 짧은 메모가 붙을 수 있습니다. Hermes 0.21보다 오래된 호스트에서는 불러올 수 있는 스킬을 나열한 한 줄도 더 붙습니다.

## 명령과 설정

설정은 명령 하나로 보고 바꿉니다. `hermes lithermes config`는 키마다 지금 값과 고를 수 있는 값을 보여 주고 아무것도 쓰지 않으며, `config <키> <값>`은 하나를 바꿉니다. 설치 프로그램의 `lithermes config`도 같은 파일을 읽고 씁니다. 키나 값이 틀리면 아무것도 바꾸지 않고 64로 끝납니다. 키는 `autonomy`, `receiptGate`, `verifyNudge`, `mark`, `look`, `cardWords`, `notice`, `autoHandoff`, `club`, `agentFile`, `autoUpdate`, `permissionMode`, `bell`, `attribution`(Hermes에 그런 설정이 없어 그렇다고만 알려 줍니다)이고, 각각의 뜻은 [안내서](./guide.ko.md#핵심-명령)에 있습니다. 직접 정한 값은 삭제해도 남습니다.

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
| `lithermes update` | 지금 npm에 물어 최신 버전을 저장된 선택 그대로 설치합니다. `--dry-run`은 줄만 출력합니다. `--yes`는 스크립트용으로 받으며 하는 일은 같고, 확장 묶음은 설치하지 않습니다 |
| `lithermes install --permission-mode safe\|balanced\|yolo` | 고른 값을 저장하고 그에 맞는 Hermes 줄(`hermes --yolo` 등)을 출력합니다. 모드는 Hermes가 실행마다 받습니다 |
| `lithermes install --auto-handoff <percent>\|off` | 자동 핸드오프가 노트를 쓸 컨텍스트 퍼센트를 정하고, 이 설치 질문을 건너뜁니다. 설치기의 다이얼도 같은 값을 묻고, 다이얼에서 Enter를 누르면 지금 설정이 그대로 남습니다 |
| `lithermes path`, `lithermes run -- <인자>` | 설치된 플러그인 폴더를 출력하고, 인자를 그대로 넣어 `hermes`를 시작합니다 |
| `lithermes extensions prune-versions` | Hermes는 확장마다 설치본 하나만 둔다고 설명하고 `prune-backups`를 가리킵니다 |

## 워크플로 지도

터미널에서는 Hermes 플러그인이 패널이나 상태 표시줄 칸을 따로 더할 수 없어서([Desktop 패널](#hermes-desktop에서)은 예외입니다), LitHermes는 지금 어디쯤인지를 답변 안에 보여 줍니다. 계획에 따라 작업하는 동안에는 답변마다 끝에 지도 한 줄이 붙습니다.

```text
🔥 LIT · lit-loop — 📝 plan ✓ › 🔨 WORK ▰▰▰▱▱▱▱ 3/7 › 🔍 · › 🏁 ·
```

| 지도 줄의 부분 | 뜻 |
| --- | --- |
| `LIT · lit-loop` | 워크플로 이름 |
| `plan ✓` · `WORK ▰▰▰▱▱▱▱ 3/7` · `🔍 ·` | 지나온 단계에는 체크가 붙고, 지금 단계는 대문자로 게이지와 끝낸 줄 수를 함께 보여 주며, 아직 닿지 않은 단계는 점으로 남습니다 |
| `3/22 · 18 blocked` | 계획에서 아직 끝나지 않은 줄 가운데 `BLOCKED:`나 `IMPOSSIBLE:`로 표시된 줄의 수입니다. 그런 줄이 있고 터미널에 자리가 있을 때만 나옵니다 |

LitHermes는 프로젝트에 저장된 계획, 실행 기록, litgoal 기준을 읽어 이 줄을 만들기 때문에, 모델이 단계마다 보고하지 않아도 따라옵니다. 저장된 것이 없는 단계는 빼고, 파일 이름이나 명령은 넣지 않습니다.

## 터미널에서 보이는 모습

**Ignition 스킨.** Hermes CLI의 겉모습도 달라집니다. 이 스킨은 시작할 때 작은 노을 마크와 `LitHermes` 버전, `LIT ready`로 맞이하고, 끝낼 때 `stay lit`이라고 인사하며, 배너를 주황·라임·아이보리·남색으로 그립니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/screens/welcome-dark.webp" /><img src="./assets/screens/welcome-light.webp" width="960" alt="demo — hermes라는 제목의 터미널 카드. ~/demo $ hermes와 잘라 낸 Hermes 배너를 뜻하는 점 줄 다음에 주황·아이보리·라임색 작은 LIT 마크, &quot;LitHermes&quot;와 &quot;LIT ready&quot; 줄, 다시 점 줄이 나옵니다. 그 아래에서 &quot;/exit&quot;를 입력하면 &quot;Shutting down… (finalizing session)&quot;에 이어 &quot;stay lit&quot;이 나옵니다." /></picture></p>

*Ignition 스킨을 고른 실제 Hermes 세션에서 얻은 출력입니다. 그림 속 줄 사이의 Hermes 배너, 팁, 경고는 잘랐습니다.*

- **스피너와 도우미.** Hermes가 일하는 동안 스피너는 `(🔥 lit)` 같은 불꽃 얼굴로 돌며 `lit-looping`, `verifying` 같은 짧은 말로 하는 일을 알려 주고, `/agents`를 입력하면 Hermes가 `delegate_task`로 보낸 도우미들을 볼 수 있습니다.
- **다른 스킨.** Ignition은 설치 중 HUD 색상 카드나 `install --hud ignition`으로 고릅니다. 다른 스킨은 `lithermes hud`로 볼 수 있고, 밝은 터미널에서는 `/skin lithermes-tokyonight-day`가 잘 읽힙니다.
- **벨.** 긴 작업 중에 자리를 비운다면 설치할 때 `--bell`을 붙이세요. 턴이 끝날 때 터미널 벨이 울리고, 붙이지 않으면 꺼져 있으며, 이미 정해 둔 `display.bell_on_complete` 값은 그대로 둡니다.
- **LIT 마크.** `lithermes install`, `doctor`, `--help`는 터미널 너비에 맞춘 큰 신스웨이브 LIT 마크와 그 아래 버전 줄로 시작합니다. 파이프, CI 로그, 에이전트의 도구 호출, UTF-8을 쓰지 않는 터미널에는 `LIT · hermes agent` 한 줄과 버전만 나옵니다. truecolor나 256색을 알리고 배경이 어둡거나 알 수 없는 터미널(기본 프로필이 밝은 Apple 터미널은 직접 켜기 전까지 막대 줄 그대로)의 클래식 CLI에서는 HUD 카드가 `🔥 LIT` 배지로 시작하는 테두리 카드로 나오고(명령을 gateway에서 실행하는 Hermes 0.23에서는 막대 줄 그대로입니다), 자리가 있으면 글 옆에 멈춘 노을 그림이 함께 나옵니다.
- **`hermes --tui`의 목표 카드.** 세션에 lit 목표가 있으면 입력창 아래에 테두리 카드가 놓입니다. 지금 단계, 목표, 어디까지 증명했는지, 다음 할 일을 보여 줍니다. Hermes가 알려 주면 지금 도는 도구, 함께 일하는 도우미, 쓰고 있는 스킬, 컨텍스트가 찬 정도도 나옵니다. 카드의 빈자리에는 작은 바다 위로 해가 집니다. 해와 바다는 작업이 도는 동안에만 움직이고, 사용자 차례가 되면 멈춥니다. 목표가 없으면 카드는 한 줄도 차지하지 않습니다. `lithermes hud card still`은 움직임을 멈추고 `lithermes hud card off`는 카드를 없앱니다. 모델이 일하는 중이고 활성 단계가 없으면 카드에 `KINDLING ●` 같은 불 단어가 나오며, `lithermes config cardWords off`로 `WORK ●`로 바꿀 수 있습니다. 배지와 막대의 끝은 터미널이 그릴 수 있으면 둥급니다.
- **Tern 사이드바의 목록.** Tern 터미널에서 `lithermes tern on`을 실행하면 `hermes --tui` 대화가 사이드바에 나오고, 답을 기다리는 대화가 맨 위에 옵니다. `lithermes tern off`는 목록을 뺍니다. [무엇을 보여 주고 무엇을 남기는지](./guide.ko.md#tern-사이드바의-목록).
- **gateway.** gateway 메시지에는 CLI 스킨이 나오지 않습니다. [스킨, 마크, 영상](./tour.ko.md).

## Hermes Desktop에서

목표와 게이트가 열렸는지, 여섯 단계 타임라인이 오른쪽 패널에 나타납니다. 기본값은 꺼짐입니다. Hermes Desktop 0.23 이상에서 Capabilities > Plugins로 가서 LitHermes를 켜세요.

Hermes Desktop용 LitHermes가 따로 있지는 않습니다. 같은 플러그인이 거기서 돌며 아래 그림의 목표 패널을 더합니다. 패널은 기준, helper 레인, 게이트를 보여 주고, 모양은 `look` 설정을 따릅니다. 카드 옵션을 고치는 화면은 없으므로 터미널에서 `hermes lithermes config`로 바꾸세요. 다음 세션부터 따라갑니다. 패널은 실제 앱에서 시험해 보지 못했으니 시험하지 않은 화면으로 보시기 바랍니다. 계획 실행 뒤의 되돌리기도 터미널 명령입니다.

<img src="./assets/desktop-pane.webp" width="360" alt="Hermes Desktop의 LitHermes 패널. 목표는 Month-end export CI green입니다. 타임라인: Plan은 기준 3개, Runs는 R003, R004, R005가 모두 stale, Review는 막힘 없음, Gate는 이유 9개로 CLOSED, Handoff는 아직 없음, Resume은 새 세션입니다. 기준 세 개는 pending이고, 실행 R005를 인용한 증거 세 줄은 stale로 표시되며, 첫 이유는 실행 뒤에 tally/export.py가 바뀌어 C001 증거 R005가 stale이라고 말합니다." />

## 설치되는 자리

Hermes Agent 0.21.3 이상과 Node.js 18 이상, 그리고 Hermes 홈에 쓸 권한이 필요합니다. 영상, 발표자료, Word 파일을 만드는 스킬과 거기에 필요한 도구는 `wjgoarxiv-skills`로 옮겨 갔으니, LitHermes 자체에는 더 필요한 것이 없습니다. LitHermes가 내 컴퓨터에 자리 잡는 곳은 세 군데이고, 채워지는 때가 서로 다릅니다.

| 위치 | 들어 있는 것 | 언제 |
| --- | --- | --- |
| Hermes 홈 | 플러그인 폴더, `config.yaml`의 플러그인 설정(백업 뒤), 스킨, 설치 기록, 업데이트 캐시와 백업 | 설치 프로그램은 여기에만 씁니다 |
| 프로젝트 `.hermes/lithermes/` | 목표와 계획과 근거, 서명된 실행 기록, 핸드오프 카드 | 그 안에서 일을 시작할 때 |
| 프로필 `skills/` | 플러그인 옆에 복사해 둔 확장 | 업그레이드나 삭제가 건드리지 않습니다 |

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/diagrams/install-map.ko.dark.png" /><img src="./assets/readme/diagrams/install-map.ko.light.png" width="960" alt="lithermes install --yes --no-style은 Hermes 홈(~/.hermes 또는 $HERMES_HOME)에 plugins/lithermes/를 복사하고, config.yaml에서 플러그인을 켜고, skins/lithermes-*.yaml을 더하고, lithermes/에 설치 기록을 남긴다. skills/&lt;id&gt;에 복사한 확장은 건드리지 않는다. 플러그인은 일하면서 프로젝트에 .hermes/lithermes/를 쓰고, lit-plan은 plans/를, /lit-handoff는 HANDOFF.md를 쓴다. 자동 업데이트는 npm에 묻고, auto-update/&lt;id&gt;/backup/에 백업을 뜨고, install --yes --no-hud를 실행한 뒤 doctor --offline으로 점검한다. 통과하면 Hermes를 다시 시작하고, 실패하면 백업을 되돌린다." /></picture></p>

LitHermes는 그림 아래쪽 줄을 따라 스스로 최신 상태를 유지합니다. 터미널에서 `install`, `check`, `doctor`를 실행하거나 대화형 Hermes CLI 세션에서 첫 메시지를 보낼 때 더 새로운 안정 버전을 찾고, 있으면 플러그인과 설정을 백업한 뒤 설치하고 `doctor --offline`을 실행하며, 무엇이든 실패하면 백업을 되돌립니다. gateway와 전체 화면 TUI는 이 방식으로 업데이트되지 않고, 업데이트를 직접 설치하고 싶다면 `LITHERMES_NO_AUTO_UPDATE=1`을 설정하면 되며, 단계와 끄는 방법은 [업데이트](./install.ko.md#업데이트)에 모두 적어 두었습니다.

## 내 컴퓨터에 남는 기록

**기록은 모두 내 컴퓨터에 남습니다.** LitHermes가 스스로 인터넷을 쓰는 일은 하나, npm에 새 버전이 있는지 묻는 것이고, `LITHERMES_NO_UPDATE_CHECK=1`을 설정하면 끌 수 있으며 `--offline`을 붙이면 그 실행에서만 건너뜁니다. 직접 시킨 일은 따로 인터넷을 씁니다. 확장을 설치하면 GitHub에서 선반을 받아 오고, 조사는 공개 페이지를 읽습니다. 프롬프트는 전과 같이 Hermes에 설정한 모델 제공자에게 갑니다. 알아 둘 점이 네 가지 있습니다.

- **실행 기록**은 플러그인이 어떤 명령이 그 종료 코드로 끝나는 것을 보았다는 사실만 보여 주고, 그 명령이 쓸모 있는 검증을 했는지는 알려 주지 않습니다.
- **테스트 감시**는 `/lit-accept-tests`가 쓰는 것으로, 개수를 프로젝트 안의 파일에 저장하므로 셸을 직접 쓸 수 있는 모델은 그 파일을 비울 수 있습니다.
- **이어 하기 제안**을 위해 새 세션은 같은 프로젝트에 있는 다른 세션의 목표 파일을 읽되, 이 설치가 Hermes 홈의 자체 키로 봉인한 목표만 대상으로 합니다. `LITHERMES_GOAL_RESUME=0`을 설정하면 끌 수 있습니다.
- **핸드오프 카드**는 Hermes가 세션을 닫을 때 써지므로, 마지막 메시지로부터 한참 뒤일 수 있습니다.

LitHermes가 쓰는 파일은 [개인정보와 로컬 기록](./privacy.md)에 모두 나와 있고, 실행 서명, Desktop 창이 쓰는 읽기 전용 경로, 플러그인이 띄우는 프로세스, 플러그인이 읽는 Hermes 내부 항목, 설치 검사 경고는 [플러그인이 확인하고 읽고 시작하는 것](./privacy.md#what-the-plugin-checks-reads-and-starts)에 정리해 두었습니다. 점검과 삭제 명령은 [설치, 업데이트, 삭제](./install.ko.md)에 있습니다.
