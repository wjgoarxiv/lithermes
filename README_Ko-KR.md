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

Hermes에게 기능 하나를 맡기면 코드를 쓰고 끝났다고 말합니다. 그런데 다음 날 보면 테스트는 한 번도 돌지 않았고, 새 세션을 열면 프로젝트 설명을 처음부터 다시 해야 합니다.

LitHermes가 있으면 같은 요청에 `lit`만 붙이면 됩니다. Hermes는 이 작업에서 "끝났다"가 무슨 뜻인지부터 적고, 실패하는 테스트를 추가해 통과시킨 다음, 무엇을 확인했고 무엇은 확인하지 못했는지 알려 줍니다. 확인이 남았는데 끝났다고 하면 답변 끝에 `⛔ LIT: not done`과 그 이유가 붙습니다. 세션이 닫히면 목표가 저장되고, 같은 프로젝트의 다음 세션이 이어받습니다.

<p align="center"><a href="#설치">설치</a> &nbsp; <a href="#빠른-시작">빠른 시작</a> &nbsp; <a href="#화면으로-보기">화면</a> &nbsp; <a href="./docs/guide.ko.md"><img src="./docs/assets/readme/lucide-book-open.svg" width="16" alt="" /> 사용 안내</a> &nbsp; <a href="./docs/skills.ko.md">스킬</a> &nbsp; <a href="./docs/guide.ko.md#안전-모델">안전</a> &nbsp; <a href="./README.md">English</a> &nbsp; <a href="https://www.npmjs.com/package/@litfamily/lithermes">npm</a></p>

<p align="center"><img src="./docs/assets/demo-ko.webp" width="960" alt="LitHermes를 쓰는 Hermes 세션의 무음 반복 영상이며, 여덟 단계마다 자막이 붙습니다. LIT 스킨이 환영 배너를 그리고, 프롬프트 &quot;lit --shout 플래그가 대문자로 출력되게 고치고, 테스트도 같이 만들어 줘&quot;로 작업이 시작되면 생각 줄에 불꽃 얼굴과 igniting, sparking, stoking 같은 불 단어가 나옵니다. goal_set이 기준 C1을 0/1로 적고, npm test가 exit 1로 실패한 뒤 패치 후에 통과합니다. node greet.js --shout Ada가 HELLO, ADA!를 출력하고 goal_complete가 실행됩니다. 마지막에 /litgoal이 목표 카드를 보여 줍니다. 증명 1/1, 실행 R001 ✗ exit 1, R002 ✓, R003 ✓, 게이트 OPEN ✓, DONE ✓입니다." /><br /><sub>요청 하나가 끝나기까지의 한 판입니다. 먼저 적는 기준, 실패한 실행과 통과한 실행, 열린 게이트, 그리고 <code>/litgoal</code>이 보여 주는 목표 카드입니다. 카드는 LitHermes의 카드 코드가 직접 그린 출력이고, 그 주변의 Hermes 화면은 다시 그린 것입니다.</sub></p> <!-- demo-gif -->

## 설치

Hermes Agent 0.21.3 이상과 Node.js 18 이상, 그리고 Hermes 홈(기본 `~/.hermes`)에 쓸 권한이 필요합니다. 이 문서는 `@litfamily/lithermes@1.1.18` 기준입니다. 아무 터미널에서나 한 번 실행하세요.

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-style
```

이 줄은 아무것도 묻지 않습니다. 플러그인을 Hermes 홈에 복사하고, `config.yaml`을 백업한 뒤 플러그인을 켭니다. 이미 골라 둔 모델과 스킨, 답변 문체는 그대로 둡니다. 끝나면 Hermes CLI와 실행 중인 gateway를 다시 시작하세요. Hermes는 시작할 때만 새 플러그인을 불러옵니다.

직접 고르고 싶다면 `--yes --no-style`을 빼세요. 모델, 스킨, 답변 문체, 종료 벨, 권한 모드, 자동 핸드오프를 쓸 컨텍스트 퍼센트, 확장 묶음을 카드 한 장씩 묻습니다. Enter를 누르면 표시된 답으로 넘어가고, 모델을 확인하기 전에는 아무것도 쓰지 않습니다.

먼저 살펴보고 싶다면 `--yes --no-style` 자리에 `--dry-run`을 넣으세요. 바뀔 내용을 모두 보여 주고 아무것도 바꾸지 않습니다. 코딩 에이전트에게 맡길 때는 [이 프롬프트](./docs/install.ko.md#코딩-에이전트에게-설치-맡기기)를 주면 됩니다. 에이전트가 승인을 기다렸다가 설치합니다. 모든 옵션과 평소 환경을 건드리지 않는 시험용 프로필은 [설치 문서](./docs/install.ko.md)에, 무엇이 어디에 놓이는지는 [레퍼런스](./docs/reference.ko.md#설치되는-자리)에 있습니다.

## 빠른 시작

프로젝트에서 Hermes를 열고 평소처럼 요청을 쓰세요. 앞이나 끝에 `lit`만 붙이면 됩니다.

```text
lit src/dates.py의 날짜 파싱 버그를 테스트와 함께 고쳐줘
```

답변은 `🔥 LIT IGNITED · litwork 🔥`로 시작합니다. 프로젝트에 테스트 명령이 있으면 Hermes가 "테스트가 통과하고 이 일이 끝나는 것"을 목표로 삼을지 먼저 묻고, `yes`나 `no`로 답하면 됩니다. 그다음 실패하는 테스트를 쓰고, 버그를 고치고, 테스트를 다시 돌린 뒤, 무엇을 확인했고 무엇은 확인하지 못했는지 알려 줍니다.

턴을 멈추려면 평소처럼 Hermes를 중단하면 됩니다. 계획을 실행하는 중이라면 `lit pause`로 멈추고, `lit resume`으로 다시 시작하고, `lit cancel`로 끝낼 수도 있습니다. 오늘 일을 접을 때 `/lit-handoff`를 입력하면 결과와 다음 할 일이 `HANDOFF.md`에 남습니다. 다음번에 같은 프로젝트에서 Hermes를 열고 `lit`만 입력하면 끝나지 않은 목표를 이어받습니다. 흐름을 놓쳤을 때는 언제든 `lit now`를 입력하세요. 지금 어디까지 왔고 내가 할 일이 무엇인지 알려 줍니다.

`lit` 없는 요청에는 이런 일이 시작되지 않습니다.

## 입력할 수 있는 말

대부분은 `lit <작업>`이면 충분합니다. 큰 작업은 한 단계씩 밟아 가세요. 앞 단계의 결과를 다음 단계가 이어받습니다.

| 하고 싶은 일 | 입력 | 얻는 것 |
| --- | --- | --- |
| 작업을 확인까지 끝내기 | `lit <작업>` | 실패하는 테스트, 수정, 확인, 짧은 보고 |
| 만들기 전에 생각하기 | `lit plan <작업>` | 글로 쓴 계획. `yes`라고 답하기 전에는 코드를 고치지 않습니다 |
| 실행 전이나 도중에 계획 점검하기 | `lit crucible` | 계획이 실패할 만한 이유, 또는 실행 중이라면 계속·수정·중단 판단 |
| 계획을 알아서 돌리기 | 그 계획에 `yes`, 또는 `/start-work <계획 파일>` | 계획을 끝까지 실행하고 보고 하나 |
| 막연한 생각 정리하기 | `/deep-interview <아이디어>` | 목표가 분명해질 때까지 이어지는 질문 |
| 작업 검토받기 | `/review-work` | 검토자 다섯이 따로 읽고 문제부터 말합니다 |
| 조사하기 | `lit research <질문>` | 출처가 붙은 답 |
| 오늘은 여기까지 | `/lit-handoff` | 결과와 다음 할 일을 파일로 저장 |
| 지금 상황 보기 | `lit now` | 끝난 일, 돌아가는 일, 지금 내가 할 일. 새 세션에서는 최근 세션들을 모은 카드 |

Telegram gateway에서는 계획과 루프 명령이 `/lit_plan`, `/lit_loop`입니다. [그림이 붙은 스킬 42개](./docs/skills.ko.md) · [모든 명령과 설정](./docs/reference.ko.md#명령과-설정)

## 화면으로 보기

아래 그림은 모두 지어낸 프로젝트를 넣어 LitHermes의 코드가 직접 그린 것입니다.

**일하는 동안** `hermes --tui`에서는 입력창 아래에 카드가 놓입니다. 목표, 어디까지 증명했는지, 다음 할 일, 곁에서 일하는 도우미가 보입니다. 클래식 CLI는 같은 목표를 답변 안의 카드로 보여 주고, Hermes Desktop 0.23 이상에서는 [전용 패널](./docs/reference.ko.md#hermes-desktop에서)을 켤 수 있습니다. 이 패널은 아직 실제 앱에서 시험해 보지 않았습니다.

<p align="center"><img src="./docs/assets/showcase/tui-working.webp" width="860" alt="hermes --tui의 목표 카드: GATE 단계, 증명 셋 중 둘, 따옴표 안의 쉼표를 지키는 목표, 통과한 실행 R001, 도우미 레인 세 개, 불러온 스킬, 컨텍스트 31퍼센트, 닫힌 게이트." /></p>

**테스트를 돌린 뒤 파일이 바뀌면** 카드가 알려 줍니다. 예전 결과는 더 이상 쳐 주지 않고, 테스트를 다시 돌릴 때까지 목표는 닫혀 있습니다.

<p align="center"><img src="./docs/assets/showcase/card-stale.webp" width="860" alt="src/parse.mjs가 바뀐 뒤의 목표 카드: 실행 R001에 stale 경고가 붙고, 다음 할 일이 그 파일을 가리키며, 게이트는 닫혀 있습니다." /></p>

**계획이 끝나면** 보고 하나가 나옵니다. 끝낸 일, 막힌 일과 그 이유, 건너뛴 단계, 파일을 되돌리는 명령이 들어 있습니다.

<p align="center"><img src="./docs/assets/showcase/ap-end-report.webp" width="860" alt="계획 실행의 종료 보고서: 끝난 행, 막힌 행, 직접 실행하라고 남긴 거절된 명령 목록, 되돌리는 명령." /></p>

**전체 지도가 보고 싶을 때는** `lit adhd recap`이 지나온 길을 그려 줍니다. 끝낸 계획, 지금 돌아가는 것, 나를 기다리는 것, 목표까지 남은 거리, 다음 한 걸음이 한 화면에 있습니다.

<p align="center"><img src="./docs/assets/showcase/recap-ko.webp" width="860" alt="지어낸 프로젝트의 lit adhd recap 지도: 날짜순으로 끝난 계획 셋, 일곱 줄 중 네 줄을 끝낸 열린 계획, 기다리는 질문 하나, 세 기준 중 둘 통과, 입력할 다음 한 걸음." /></p>

[화면 더 보기](./docs/reference.ko.md#화면-더-보기) · [첫 실행부터 따라가는 둘러보기와 짧은 영상](./docs/tour.ko.md)

## 자리를 비운 사이에 돌리기

`lit plan <작업>`으로 계획을 쓰고 `yes`라고 답하세요. LitHermes가 프로젝트 파일을 먼저 복사해 두고, Hermes가 아무것도 묻지 않고 계획을 한 줄씩 실행합니다. push, 태그, 배포, 버전 올리기, 비밀 읽기, `sudo`, 프로젝트 밖에 쓰기는 하지 않습니다. 이런 단계는 건너뛰고, 직접 실행할 수 있는 명령으로 보고에 적어 둡니다. 결과가 마음에 들지 않으면 보고에 나온 `hermes lithermes restore <run id>`로 저장해 둔 파일을 되돌리세요.

Hermes에는 한계가 두 가지 있습니다. 턴이 끝난 뒤에도 실행을 이어 가게 할 확실한 방법을 플러그인에게 주지 않아서, 실행이 중간에 멈추면 다음 메시지를 보낼 때 이어집니다. 대화를 압축하는 일도 플러그인이 할 수 없습니다. 긴 세션이라면 `/lit-handoff auto on 60`을 켜 두세요. 컨텍스트가 60% 차면 Hermes가 핸드오프를 쓰고, 그다음 `/compact`를 직접 실행하면 됩니다. 기본값이 꺼짐이고, 숫자는 1에서 99 사이에서 고릅니다.

[실행이 움직이는 방식과 먼저 묻는 실행](./docs/reference.ko.md#계획은-질문-없이-끝까지-실행됩니다) · [자동 핸드오프](./docs/automatic-handoff.ko.md) · [자리를 비웠을 때 오는 메시지](./docs/reference.ko.md#자리를-비울-때)

## 확장

LitHermes의 코어는 그 자체로 완성되어 있고, 혼자서도 제대로 돌아갑니다. 파일을 만드는 스킬 열일곱 개는 LitFamily 확장이 되어 확장 선반 [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills)에 있습니다. 쓰는 것만 골라 LitHermes 옆에 설치하면 LitFamily를 온전히 쓸 수 있습니다. 미리 준비할 것은 없습니다. `lit`으로 발표자료를 부탁하면 Hermes가 설치할지 한 번 묻고, 예라고 하면 설치해서 발표자료까지 만듭니다.

| 용도 | 확장 |
| --- | --- |
| 발표자료와 문서 | `lit-pptx`, `lit-docx` |
| 엑셀 통합 문서 | `lit-xlsx` |
| 그림 | `lit-diagram-drawer`, `lit-schematic`, `lit-scientific-visualization` |
| 웹 화면과 화면 점검 | `frontend-ui-ux`, `visual-qa` |
| 짧은 영상과 README 커버 | `lit-typographic-motion`, `readme-studio` |
| 3D 장면 | `3d-director`, `3d-build`, `3d-lookdev`, `3d-assets`, `3d-web`, `3d-review`, `3d-plant` |

3D 장면 스킬은 Hermes가 먼저 묻는 요청이 없습니다. `install` 끝의 확장 묶음 질문(기본값은 아니오)에 예라고 하거나 `npx --package @litfamily/lithermes@latest -- lithermes extensions install --family 3dscenes`를 실행하세요. 렌더링에는 Blender가 필요하고, 묶음이 설치해 주지는 않습니다.

아래 두 그림은 팩의 예시이고, LitHermes가 직접 그린 것은 아닙니다.

**`lit-schematic`으로 그린 도면입니다.** 탱크, 펌프, 히터, 교반 반응기를 실제 생김새대로 P&ID 한 장에 담았습니다.

<p align="center"><img src="./docs/assets/showcase/pid-reactor-feed.webp" width="860" alt="팩의 예시: 검은 선으로 그린 반응기 공급 라인 P&amp;ID. 공급 탱크 TK-101, 펌프 P-101, 히터 E-101, 교반 반응기 R-101을 정면에서 본 모습으로 그렸고, 제어 밸브 TV-201과 LV-101, 안전밸브 PSV-101, 계기 기호, 범례, 표제란이 있습니다." /></p>

**`3d-plant`로 만든 3D 그림입니다.** 가스 하이드레이트 실험 장치의 P&ID를 읽어 3D로 옮겼습니다.

<p align="center"><img src="./docs/assets/showcase/3d-lab-rig.webp" width="860" alt="팩의 예시: 가스 하이드레이트 실험 장치의 실사 렌더. 빨간 가스 실린더 옆 실험대에 시린지 펌프, 가스 크로마토그래프, 유리 수조에 담긴 강철 뷰 셀이 놓여 있고, 바닥의 칠러가 검은 호스 두 가닥으로 수조와 이어져 있습니다." /></p>

[직접 설치하고, 업데이트하고, 빼는 방법](./docs/skills.ko.md#wjgoarxiv-skills로-옮겨-간-스킬)

## 점검, 업데이트, 삭제

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --offline   # 제대로 설치됐는지 확인
npx --yes --package @litfamily/lithermes@latest -- lithermes update             # 지금 최신 버전 받기
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes    # LitHermes 삭제
```

오프라인 점검에서 `loaded plugin`이 PARTIAL로 나오는 것은 정상입니다. `update`를 직접 쓸 일은 드뭅니다. 터미널에서 쓰는 동안 LitHermes가 새 버전을 찾아 백업한 뒤 설치하고, 점검에 실패하면 예전으로 되돌리기 때문입니다. [문제가 생겼을 때](./docs/install.ko.md#문제가-생겼을-때)

## 더 알아보기

| 문서 | 내용 |
| --- | --- |
| [사용 안내](./docs/guide.ko.md) | 모든 명령, 자연어 경로, 모델, 스킨, 안전 |
| [레퍼런스](./docs/reference.ko.md) | 긴 실행, 모든 설정, 더 많은 화면, 데스크톱 패널, 저장되는 위치 |
| [스킬과 명령](./docs/skills.ko.md) | 스킬마다 한 줄과 그림 하나 |
| [설치, 업데이트, 삭제](./docs/install.ko.md) | 설치 옵션 전부, 업데이트 방식, 문제 해결 |
| [둘러보기](./docs/tour.ko.md) | 첫 실행 화면과 짧은 영상 |
| [자동 핸드오프](./docs/automatic-handoff.ko.md), [작동 방식](./docs/how-it-works.ko.md) | 압축을 사이에 둔 인계, 요청 하나가 지나는 길 |
| [개인정보](./docs/privacy.md), [이전 안내](./docs/migration.md) | 내 컴퓨터에 쓰이는 것, 바뀐 이름 |
| [npm 안내](./packages/lithermes-installer/README_Ko-KR.md), [플러그인 계약](./packages/lithermes-installer/assets/lithermes-plugin/README.md), [변경 기록](./CHANGELOG.md) | 패키지, Python 플러그인, 버전마다 바뀐 점 |

## LitFamily

LitHermes는 일곱 제품 가운데 하나입니다. [LitFamily](https://github.com/wjgoarxiv/litfamily) 제품은 저마다 코딩 에이전트 하나에 맞춰 만들었고 따로 동작하니, 쓰는 것 하나만 설치하면 됩니다. LitFamily 페이지에서 나란히 볼 수 있습니다.

같은 프로젝트를 두 번 설명하는 수고를 LitHermes가 덜어 주었다면 GitHub 스타를 눌러 주세요. 다른 Hermes 사용자가 찾는 데 도움이 됩니다.

기여하고 싶다면 [기여 안내](./CONTRIBUTING.md)부터 읽어 주세요. 질문은 [지원](./SUPPORT.md)으로, 보안 제보는 [보안](./SECURITY.md) 절차를 따라 보내 주시고, [행동 강령](./CODE_OF_CONDUCT.md)은 모두에게 적용됩니다. LitHermes와 LitFamily의 이름과 로고는 MIT License가 아니라 [상표 정책](./TRADEMARK.md)을 따릅니다. 포크는 자기 이름을 달고 얼마든지 만들어도 됩니다.

<a href="./LICENSE"><img src="./docs/assets/readme/lucide-shield-check.svg" width="16" alt="" /> MIT License</a>
