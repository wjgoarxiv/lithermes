<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="./docs/assets/cover-motion-still.webp" /><img src="./docs/assets/cover-motion.webp" width="100%" alt="LitFamily 모션 커버: 노을빛 터미널 화면입니다. LitHermes의 모서리가 둥근 목표 카드가 단계 지도, 증명 게이지, 목표, 실행 기록, 게이트와 함께 화면을 두르고, 가운데는 픽셀 글자 LITFAMILY와 줄무늬 해가 채우며, 여덟 제품 이름 줄에서 LITHERMES가 켜지고, 아래에서는 Hermes 프롬프트에 요청이 입력됩니다." /></picture></p>

# LitHermes

**Keep the work lit.**

LitHermes는 [Hermes Agent](https://github.com/NousResearch/hermes-agent)에 붙여 쓰는 추가 기능입니다. 요청 앞에 `lit`을 붙이면 Hermes가 일을 정말 끝냈는지 증명해야 합니다. 확인도 없이 "다 됐다"고 하면 답변 끝에 빠진 것이 나옵니다.

## 설치

```sh
npx @litfamily/lithermes@latest install
```

아무 터미널에서나 한 번 실행하세요. Hermes Agent 0.21.3 이상과 Node.js 18 이상, 그리고 Hermes 홈(기본 `~/.hermes`)에 쓸 권한이 필요합니다.

- **먼저 살펴보기:** `npx @litfamily/lithermes@latest install --dry-run`은 바뀔 내용을 모두 보여 주고 아무것도 바꾸지 않습니다.
- **다시 빼기:** `npx @litfamily/lithermes@latest uninstall --yes`가 플러그인을 지웁니다. 저장해 둔 설정, 스킨 파일, 프로젝트에 쌓인 기록은 남습니다.

**설치한 다음에는 이렇게 하세요.**

1. 카드로 하나씩 나오는 질문에 답합니다. 모델, 스킨, 답변 문체, 종료 벨, 권한 모드, 자동 인계 메모, 스킬 팩을 묻습니다. Enter를 누르면 표시된 답으로 넘어갑니다. 종료 벨과 스킬 팩은 Enter가 **아니오**입니다. 파일은 모델을 확인한 뒤에야 쓰기 시작합니다. Hermes에 정해 둔 모델이 없다면 계정이 있는 제공자를 고르세요.
2. Hermes CLI를 끄고 다시 시작합니다. 게이트웨이(텔레그램 같은 메신저 연결)를 쓰고 있다면 그것도 다시 시작하세요. Hermes는 시작할 때만 새 플러그인을 불러옵니다. 그 밖에 승인할 것은 없습니다.
3. 프로젝트를 열고 다음 요청 앞에 `lit`을 붙입니다.

아이콘 글꼴이 없으면 설치 프로그램이 작은 글꼴 하나를 묻지 않고 추가합니다(macOS와 Linux). 질문 없이 설치하려면 `--yes --no-style`을 붙이세요. `npx @litfamily/lithermes@latest install --yes --no-style`은 지금 쓰는 모델, 스킨, 답변 문체를 그대로 둡니다. 이 문서는 `@litfamily/lithermes@1.1.27` 기준입니다.

[설치 옵션 전부와 시험용 프로필](./docs/install.ko.md) · [파일을 쓰는 폴더 전부](./docs/reference.ko.md#설치되는-자리) · [코딩 에이전트에게 줄 프롬프트](./docs/install.ko.md#코딩-에이전트에게-설치-맡기기)(바뀔 내용을 보여 주고 승인을 기다립니다)

<p align="center">
<a href="https://www.npmjs.com/package/@litfamily/lithermes"><img src="https://img.shields.io/npm/v/%40litfamily%2Flithermes?style=flat-square&label=npm&labelColor=080d14&color=ff6337" alt="npm 버전" /></a>
<a href="https://www.npmjs.com/package/@litfamily/lithermes"><img src="https://img.shields.io/npm/dm/%40litfamily%2Flithermes?style=flat-square&label=downloads&labelColor=080d14&color=ff6337" alt="월간 npm 다운로드 수" /></a>
<a href="./LICENSE"><img src="https://img.shields.io/github/license/wjgoarxiv/lithermes?style=flat-square&labelColor=080d14&color=d7f75b" alt="MIT 라이선스" /></a>
<a href="https://github.com/wjgoarxiv/lithermes/stargazers"><img src="https://img.shields.io/github/stars/wjgoarxiv/lithermes?style=flat-square&labelColor=080d14&color=f2efdf" alt="GitHub 스타 수" /></a>
</p>

<p align="center"><a href="#설치">설치</a> &nbsp; <a href="#빠른-시작">빠른 시작</a> &nbsp; <a href="#알아-둘-한계">한계</a> &nbsp; <a href="./docs/guide.ko.md"><img src="./docs/assets/readme/lucide-book-open.svg" width="16" alt="" /> 사용 안내</a> &nbsp; <a href="./docs/skills.ko.md">스킬</a> &nbsp; <a href="./docs/guide.ko.md#안전-모델">안전</a> &nbsp; <a href="./README.md">English</a> &nbsp; <a href="https://www.npmjs.com/package/@litfamily/lithermes">npm</a></p>

## 쓰기 전과 후

**쓰기 전.** Hermes에게 버그를 고쳐 달라고 합니다. 코드를 고치고 끝났다고 말합니다. 다음 날 보면 테스트는 마지막 수정 전에 돌린 것이거나, 아예 돌린 적이 없습니다.

**`lit`을 붙이면.** 같은 요청 앞에 한 단어만 더합니다. Hermes는 이 작업에서 "끝났다"가 무슨 뜻인지부터 적습니다. 증명할 항목을 적은 짧은 목록입니다. LitHermes는 그 목록을 보관하고 테스트 명령을 지켜봅니다. 테스트가 통과한 뒤에 Hermes가 파일을 또 고치고는 다 됐다고 말했다고 해 봅시다. 답변 끝에 이런 줄이 붙습니다.

```text
⛔ LIT: not done — C001 evidence R001 is stale: src/dates.py changed after the run (re-run the tests)
```

테스트를 돌린 뒤에 `src/dates.py`가 바뀌었으니 테스트를 다시 돌리라는 뜻입니다. `C001`은 목록의 첫 항목, `R001`은 첫 번째 테스트 실행입니다. 파일이 달라졌으므로 예전 테스트 결과는 무효가 됩니다. 터미널에 뜨는 작은 창인 목표 카드에도 똑같이 나옵니다. 아래는 다른 작업인 CSV 파서의 카드입니다. 게이트(gate)는 "끝났다"를 인정할지 정하는 검사이고, 지금은 닫혀 있습니다.

<p align="center"><img src="./docs/assets/showcase/card-stale.webp" width="820" alt="src/parse.mjs가 바뀐 뒤의 목표 카드: 실행 R001에 stale 경고가 붙고, 다음 할 일이 그 파일을 가리키며, 게이트는 닫혀 있습니다." /></p>

Hermes가 테스트를 다시 돌립니다. 세 항목이 모두 증명되고, 게이트가 열리고, 이제 정말 끝난 것입니다.

<p align="center"><img src="./docs/assets/showcase/card-done.webp" width="820" alt="같은 목표 카드의 마지막 모습: 세 항목이 모두 증명됐고, 실행 R002가 통과했고, 게이트가 열렸고, 카드에 DONE이 나옵니다." /></p>

요청 하나가 처음부터 끝까지 처리되는 모습입니다.

<p align="center"><img src="./docs/assets/demo-ko.webp" width="960" alt="LitHermes를 쓰는 Hermes 세션의 무음 반복 영상이며, 여덟 단계마다 자막이 붙습니다. LIT 스킨이 환영 배너를 그리고, 프롬프트 &quot;lit --shout 플래그가 대문자로 출력되게 고치고, 테스트도 같이 만들어 줘&quot;로 작업이 시작되면 생각 줄에 불꽃 얼굴과 igniting, sparking, stoking 같은 불 단어가 나옵니다. goal_set이 기준 C1을 0/1로 적고, npm test가 exit 1로 실패한 뒤 패치 후에 통과합니다. node greet.js --shout Ada가 HELLO, ADA!를 출력하고 goal_complete가 실행됩니다. 마지막에 /litgoal이 목표 카드를 보여 줍니다. 증명 1/1, 실행 R001 ✗ exit 1, R002 ✓, R003 ✓, 게이트 OPEN ✓, DONE ✓입니다." /></p> <!-- demo-gif -->

<p align="center"><sub>영상은 예전 릴리스에 LIT 스킨을 켜고 만들었습니다. 스킨은 설치할 때 고를 수 있습니다. 카드는 LitHermes가 직접 만든 출력이고, 그 주변의 Hermes 화면은 다시 그린 것입니다.</sub></p>

## 빠른 시작

프로젝트에서 Hermes를 열고 평소처럼 요청을 쓰세요. 앞이나 끝에 `lit`만 붙이면 됩니다.

```text
lit src/dates.py의 날짜 파싱 버그를 테스트와 함께 고쳐줘
```

답변은 `🔥 LIT IGNITED · litwork 🔥`로 시작합니다. 프로젝트에 테스트 명령이 있으면 "테스트가 통과하고 이 일이 끝나는 것"을 목표로 삼을지 Hermes가 먼저 묻고, `yes`나 `no`로 답하면 됩니다. 그다음 실패하는 테스트를 쓰고, 버그를 고치고, 테스트를 다시 돌린 뒤, 무엇을 확인했고 무엇은 확인하지 못했는지 알려 줍니다.

대부분은 이것으로 충분합니다. 알아 두면 좋은 말이 몇 가지 더 있습니다.

| 입력 | 얻는 것 |
| --- | --- |
| `lit plan <작업>` | 글로 쓴 계획. `yes`라고 답하기 전에는 코드를 고치지 않습니다 |
| `/review-work` | 검토자 다섯이 변경을 따로 읽고 문제부터 말합니다 |
| `lit research <질문>` | 출처가 붙은 답 |
| `handoff` | 결과와 다음 할 일을 `HANDOFF.md`에 저장 |
| `lit now` | 끝난 일, 돌아가는 일, 지금 내가 할 일 |

`lit`을 붙이지 않으면 Hermes는 평소처럼 일합니다. 예외가 두 가지 있습니다. "현재 상황은?"처럼 상황만 묻는 말에는 `lit now`와 같은 답이 나옵니다. 그래프나 다이어그램을 그리는 확장을 설치해 두었다면, 그런 그림을 부탁할 때 Hermes가 그 확장을 권할 수 있습니다.

[시작하는 방법 전부](./docs/reference.ko.md#시작하는-방법) · [모든 명령과 설정](./docs/reference.ko.md#명령과-설정) · [첫 실행 둘러보기](./docs/tour.ko.md)

## LitHermes가 잘하는 일

### 확인했다는 말도 확인합니다

테스트 명령이 오류 없이 끝나는 것을 LitHermes가 직접 봐야 통과로 칩니다. Hermes가 통과했다고 쓰는 것만으로는 부족합니다. 도중에 테스트를 지우거나, 건너뛰게 하거나, 느슨하게 고치면 목표는 닫힌 채로 남습니다. 그 변경은 나만 받아들일 수 있고, 그때는 `/lit-accept-tests <이유>`를 직접 입력합니다.

`lit`을 쓴 세션에서 이렇게 동작합니다. 그런 세션이 목표도 정하지 않고 스스로 돌린 검사도 통과하지 않은 채 끝났다고 말해도 `⛔ LIT: not done` 줄이 붙습니다. ["끝"을 받쳐 주는 것](./docs/reference.ko.md#끝을-받쳐-주는-것)

### 자리를 비운 사이에 계획을 처리합니다

`lit plan <작업>`을 입력하고, 계획을 읽은 뒤 `yes`라고 답하세요. LitHermes가 프로젝트 파일의 사본을 저장합니다. 그다음 Hermes가 계획을 한 줄씩 처리하고, 그동안 아무것도 묻지 않습니다. push, 태그, 배포, 버전 올리기, 비밀 정보 읽기, `sudo`, 프로젝트 밖에 쓰기는 건너뛰고 따로 적어 둡니다. 커밋은 계획에 적힌 브랜치에만 합니다.

끝나면 보고서 하나가 나옵니다. 끝낸 일, 막힌 일과 그 이유, 건너뛴 단계가 들어 있습니다. 결과가 마음에 들지 않으면 보고서에 나온 `hermes lithermes restore <run id>` 줄을 프로젝트 폴더에서 실행하세요. 저장해 둔 파일이 돌아옵니다.

<p align="center"><img src="./docs/assets/showcase/ap-end-report.webp" width="820" alt="계획 실행의 종료 보고서: 끝난 행, 막힌 행, 직접 실행하라고 남긴 거절된 명령 목록, 되돌리는 명령." /></p>

자리를 비우기 전에 두 가지를 알아 두세요. 첫째, 실행이 중간에 멈출 수 있습니다. 답변이 끝난 뒤에도 일을 이어 갈 확실한 방법을 Hermes가 플러그인에게 주지 않기 때문입니다. 이때 `continue`처럼 아무 메시지나 보내면 이어집니다. 둘째, 사본을 저장하려면 Git이 필요합니다. Git이 없으면 위험할 수 있는 단계는 내 답을 기다립니다. [실행이 움직이는 방식과 먼저 묻는 실행](./docs/reference.ko.md#계획은-질문-없이-끝까지-실행됩니다)

### 어디서 멈췄는지 기억합니다

멈추기 전에 `handoff`를 입력하면 Hermes가 결과와 다음 할 일을 `HANDOFF.md`에 적습니다. 다음번에 그 파일을 읽어 달라고 하세요. 끝내지 못한 목표는 저절로 저장됩니다. 같은 프로젝트의 다음 세션이 그 목표를 알려 주고, `lit`만 입력하면 이어받습니다. 흐름을 놓쳤다면 `lit now`를 입력하세요.

대화가 길어졌을 때 이 기록을 알아서 남기게 할 수도 있습니다. 이 자동 인계 메모는 기본값이 꺼짐입니다. `/lit-handoff auto on 60`을 입력하면 컨텍스트가 60% 찼을 때 메모를 쓰고, 숫자는 1에서 99 사이에서 고릅니다. 그다음 `/compact`는 직접 실행하세요. Hermes는 플러그인에게 대화를 압축하는 방법을 열어 두지 않습니다. [자동 인계 메모(자동 핸드오프)](./docs/automatic-handoff.ko.md)

### 일하는 모습이 보입니다

`hermes --tui`에서는 세션에 목표가 생기면 입력창 아래에 카드가 나옵니다. 목표, 어디까지 증명했는지, 다음 할 일, 곁에서 일하는 도우미가 보입니다. 모델이 생각하는 동안에는 `KINDLING ●` 같은 불 단어가 나옵니다. 클래식 CLI는 같은 목표를 답변 안의 카드로 보여 줍니다.

<p align="center"><img src="./docs/assets/showcase/tui-working.webp" width="820" alt="hermes --tui의 목표 카드: GATE 단계, 증명 셋 중 둘, 따옴표 안의 쉼표를 지키는 목표, 통과한 실행 R001, 도우미 레인 세 개, 불러온 스킬, 컨텍스트 31퍼센트, 닫힌 게이트." /></p>

[화면 더 보기](./docs/reference.ko.md#화면-더-보기)

### Tern 사이드바에 채팅 목록을 띄웁니다

[Tern](https://docs.stencil.so/tern/)은 터미널 앱입니다. 그 사이드바에 `hermes --tui` 채팅을 목록으로 띄울 수 있고, 내 답을 기다리는 채팅이 맨 위에 옵니다. 행마다 채팅이 어디까지 왔는지 보입니다. 묻고 있는 질문, 끝났다는 표시, 또는 단계와 증명한 개수입니다. 목표 카드는 다른 터미널에서처럼 채팅 안에 그대로 나옵니다. 설치 프로그램이 Tern을 찾으면 한 번 묻고, Enter는 아니오입니다. 나중에 `lithermes tern on`으로 넣을 수도 있습니다. [Tern 사이드바의 목록](./docs/guide.ko.md#tern-사이드바의-목록)

<p align="center"><img src="./docs/assets/showcase/tern-chats.webp" width="820" alt="hermes --tui 채팅 세 개가 열린 Tern. 사이드바에는 travel-blog가 질문(Which one should come first?)과 함께 맨 위에, 그다음 증명 1/1로 끝난 recipe-api가, 그다음 게이트 단계에서 증명 3/6인 bakery가 있습니다. 열린 bakery 채팅에는 방금 쓴 테스트 파일이 보이고, 입력창 아래 목표 카드에는 증명 3/6과 닫힌 게이트가 나옵니다." /><br /><sub>Tern에서 연 Hermes 채팅 세 개. 답은 같은 컴퓨터에서 도는 대역 모델이 냅니다.</sub></p>

## 이런 일도 합니다

- **휴대폰에서 이어 쓰기.** Hermes를 텔레그램 같은 메신저에 연결해 두었다면 거기서도 같은 말이 통합니다. 텔레그램에서는 계획과 루프 명령이 `/lit_plan`, `/lit_loop`입니다. [자리를 비웠을 때 오는 메시지](./docs/reference.ko.md#자리를-비울-때)
- **계획의 약한 곳 찾기.** `lit crucible`은 계획이 실패할 만한 이유를 알려 줍니다. 실행 중에는 계속, 고침, 멈춤 가운데 하나로 답합니다.
- **막연한 생각 정리하기.** `/deep-interview <아이디어>`는 목표가 분명해질 때까지 질문합니다.
- **한국어와 영어 글 다듬기.** `/lit-humanizer`는 뜻을 지키면서 초안을 자연스럽게 고칩니다.
- **Hermes Desktop에서 목표 보기.** 0.23 이상에는 [전용 패널](./docs/reference.ko.md#hermes-desktop에서)이 있고, 직접 켜야 나옵니다. 실제 앱에서 시험하는 일은 아직 남아 있습니다.

[그림으로 보는 스킬 42개 전체](./docs/skills.ko.md)

## 확장

LitHermes의 코어는 그 자체로 완성되어 있고, 혼자서도 제대로 돌아갑니다. 파일을 만드는 스킬 열일곱 개는 따로 설치하는 LitFamily 확장이고, [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills)에 있습니다. 쓰는 것만 골라 LitHermes 옆에 설치하면 LitFamily를 온전히 쓸 수 있습니다. `lit`으로 발표자료를 부탁하면 Hermes가 설치할지 한 번 묻고, 예라고 하면 설치해서 발표자료까지 만듭니다.

| 용도 | 확장 |
| --- | --- |
| 발표자료와 문서 | `lit-pptx`, `lit-docx` |
| 엑셀 통합 문서 | `lit-xlsx` |
| 그림 | `lit-diagram-drawer`, `lit-schematic`, `lit-scientific-visualization` |
| 웹 화면과 화면 점검 | `frontend-ui-ux`, `visual-qa` |
| 짧은 영상과 README 커버 | `lit-typographic-motion`, `readme-studio` |
| 3D 장면 | `3d-director`, `3d-build`, `3d-lookdev`, `3d-assets`, `3d-web`, `3d-review`, `3d-plant` |

3D 장면 스킬은 Hermes가 먼저 권하지 않습니다. 설치할 때 스킬 팩에 예라고 답하거나 `npx --package @litfamily/lithermes@latest -- lithermes extensions install --family 3dscenes`를 실행하세요. 렌더링에 필요한 Blender는 직접 설치해야 합니다.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/pid-reactor-feed.webp" width="400" alt="팩의 예시: 검은 선으로 그린 반응기 공급 라인 P&amp;ID. 공급 탱크 TK-101, 펌프 P-101, 히터 E-101, 교반 반응기 R-101을 정면에서 본 모습으로 그렸고, 제어 밸브 TV-201과 LV-101, 안전밸브 PSV-101, 계기 기호, 범례, 표제란이 있습니다." /><br /><sub><code>lit-schematic</code>으로 그린 공정도입니다.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/3d-lab-rig.webp" width="400" alt="팩의 예시: 가스 하이드레이트 실험 장치의 실사 렌더. 빨간 가스 실린더 옆 실험대에 시린지 펌프, 가스 크로마토그래프, 유리 수조에 담긴 강철 뷰 셀이 놓여 있고, 바닥의 칠러가 검은 호스 두 가닥으로 수조와 이어져 있습니다." /><br /><sub><code>3d-plant</code>가 다른 도면을 읽고 만든 실험 장치입니다.</sub></td></tr>
</table>

[직접 설치하고, 업데이트하고, 빼는 방법](./docs/skills.ko.md#wjgoarxiv-skills로-옮겨-간-스킬)

## 알아 둘 한계

- **Hermes는 여전히 틀릴 수 있습니다.** LitHermes는 테스트하고 보고하게 만듭니다. 결과를 쓰기 전에 보고를 읽어 보세요.
- **push를 막는 보호 장치에는 빈틈이 있습니다.** Hermes가 혼자 계획을 처리하는 동안 명령을 글로 읽고 판단합니다. 그래서 Hermes가 쓴 스크립트가 하는 일을 놓칠 수 있습니다. 샌드박스를 대신하지는 못합니다. [안전](./docs/guide.ko.md#안전-모델)
- **사본에서 빠지는 파일이 있습니다.** 5 MB가 넘는 파일, `node_modules`, `.env` 파일, 키 파일입니다. 아주 큰 프로젝트에서는 가장 큰 폴더도 빠지고, 보고서에 그 이름이 나옵니다.
- **도우미는 모두 같은 모델을 씁니다.** Hermes에는 도우미용 모델 설정이 하나뿐이라, 검토자에게만 다른 모델을 주는 방법은 없습니다.
- **업데이트를 확인하러 인터넷에 접속합니다.** 터미널에서 쓸 때 npm에서 새 릴리스를 찾아보며, [끌 수 있습니다](./docs/install.ko.md#업데이트). [개인정보(영어)](./docs/privacy.md)

## 점검, 업데이트, 삭제

```sh
npx @litfamily/lithermes@latest doctor --offline
```

`doctor`는 모두 제자리에 있는지 확인합니다. 오프라인 점검에서 `loaded plugin`이 PARTIAL로 나오는 것은 정상입니다. 클래식 Hermes CLI를 쓰면 새 릴리스가 알아서 설치됩니다. LitHermes가 먼저 백업하고, 점검에 실패하면 되돌립니다. `hermes --tui`나 게이트웨이만 쓴다면 가끔 `npx @litfamily/lithermes@latest update`를 실행하세요. LitHermes를 빼려면 `uninstall --yes`를 쓰면 됩니다. [문제가 생겼을 때](./docs/install.ko.md#문제가-생겼을-때)

## 더 알아보기

| 문서 | 내용 |
| --- | --- |
| [사용 안내](./docs/guide.ko.md) | 모든 명령, 자연어 경로, 모델, 스킨, 안전 |
| [레퍼런스](./docs/reference.ko.md) | 긴 실행, 모든 설정, 더 많은 화면, 데스크톱 패널, 저장되는 위치 |
| [스킬과 명령](./docs/skills.ko.md) | 스킬마다 한 줄과 그림 하나 |
| [설치, 업데이트, 삭제](./docs/install.ko.md) | 설치 옵션 전부, 업데이트 방식, 문제 해결 |
| [둘러보기](./docs/tour.ko.md) | 첫 실행 화면과 짧은 영상 |
| [자동 인계 메모](./docs/automatic-handoff.ko.md), [작동 방식](./docs/how-it-works.ko.md) | 압축을 사이에 둔 인계, 요청 하나가 지나는 길 |
| [개인정보](./docs/privacy.md), [이전 안내](./docs/migration.md) | 내 컴퓨터에 쓰이는 것, 바뀐 이름 |
| [npm 안내](./packages/lithermes-installer/README_Ko-KR.md), [플러그인 계약](./packages/lithermes-installer/assets/lithermes-plugin/README.md), [변경 기록](./CHANGELOG.md) | 패키지, Python 플러그인, 버전마다 바뀐 점 |

## LitFamily

LitHermes는 여덟 제품 가운데 하나입니다. LitFamily 제품은 저마다 자기 코딩 에이전트에 맞춰 만들었고 따로 동작하니, 쓰는 것 하나만 설치하면 됩니다. 다른 에이전트도 쓴다면 [LitFamily 페이지](https://github.com/wjgoarxiv/litfamily)에서 나란히 볼 수 있습니다.

같은 프로젝트를 두 번 설명하는 수고를 LitHermes가 덜어 주었다면 GitHub 스타를 눌러 주세요. 다른 Hermes 사용자가 찾는 데 도움이 됩니다.

기여하고 싶다면 [기여 안내](./CONTRIBUTING.md)부터 읽어 주세요. 질문은 [지원](./SUPPORT.md)으로, 보안 제보는 [보안](./SECURITY.md) 절차를 따라 보내 주시고, [행동 강령](./CODE_OF_CONDUCT.md)은 모두에게 적용됩니다.

LitHermes는 Hermes Agent를 만든 Nous Research와 제휴 관계가 없는 독립 프로젝트입니다. LitHermes와 LitFamily의 이름과 로고에는 MIT License 대신 [상표 정책](./TRADEMARK.md)이 적용됩니다. 포크는 자기 이름을 달고 얼마든지 만들어도 됩니다.

<a href="./LICENSE"><img src="./docs/assets/readme/lucide-shield-check.svg" width="16" alt="" /> MIT License</a>
