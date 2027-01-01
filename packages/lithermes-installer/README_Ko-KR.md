<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/cover-motion-still.webp" /><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/cover-motion.webp" width="100%" alt="LitFamily 모션 커버: 노을빛 터미널 화면입니다. LitHermes의 모서리가 둥근 목표 카드가 단계 지도, 증명 게이지, 목표, 실행 기록, 게이트와 함께 화면을 두르고, 가운데는 픽셀 글자 LITFAMILY와 줄무늬 해가 채우며, 여덟 제품 이름 줄에서 LITHERMES가 켜지고, 아래에서는 Hermes 프롬프트에 요청이 입력됩니다." /></picture></p>

<p align="center">
<a href="#설치"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/badge-version.svg" alt="1.1.30" /></a>
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/LICENSE"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/badge-license.svg" alt="MIT license" /></a>
</p>

<p align="center">
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/docs/guide.ko.md"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/lucide-book-open.svg" width="16" alt="" /> 안내</a> &nbsp;
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/LICENSE"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/lucide-shield-check.svg" width="16" alt="" /> MIT</a>
</p>

# LitHermes

**Keep the work lit.**

LitHermes는 [Hermes Agent](https://github.com/NousResearch/hermes-agent)에 붙여 쓰는 추가 기능입니다. 요청 앞에 `lit`을 붙이면 Hermes가 일을 정말 끝냈는지 증명해야 합니다. 확인도 안 하고 "다 됐다"고 하면 답변 끝에 `⛔ LIT: not done`과 빠진 것이 붙습니다. 테스트를 돌린 뒤에 바뀐 파일이 그런 예입니다.

**[GitHub의 README와 문서](https://github.com/wjgoarxiv/lithermes/blob/main/README_Ko-KR.md)** · [English](https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/README.md)

## 설치

```sh
npx @litfamily/lithermes@latest install
```

Hermes Agent 0.21.3 이상과 Node.js 18 이상, 그리고 Hermes 홈(기본 `~/.hermes`)에 쓸 권한이 필요합니다. Hermes에 내장된 Python은 3.10 이상이어야 합니다.

- **먼저 살펴보기:** `npx @litfamily/lithermes@latest install --dry-run`은 바뀔 내용을 모두 보여 주고 아무것도 바꾸지 않습니다.
- **다시 빼기:** `npx @litfamily/lithermes@latest uninstall --yes`. 설정과 프로젝트 기록은 남습니다.
- **질문 없이 설치하기:** `npx @litfamily/lithermes@latest install --yes --no-style`은 지금 쓰는 모델, 스킨, 답변 문체를 그대로 둡니다.

설치 프로그램은 카드로 하나씩 묻고, Enter를 누르면 표시된 답으로 넘어갑니다. 종료 벨과 스킬 팩은 Enter가 **아니오**입니다. 끝나면 Hermes CLI와 실행 중인 게이트웨이(텔레그램 같은 메신저 연결)를 다시 시작하세요. [설치 옵션 전부](https://github.com/wjgoarxiv/lithermes/blob/main/docs/install.ko.md)

## 첫 작업

```text
lit src/dates.py의 날짜 파싱 버그를 테스트와 함께 고쳐줘
```

답변은 `🔥 LIT IGNITED · litwork 🔥`로 시작합니다. Hermes가 실패하는 테스트를 쓰고, 버그를 고치고, 테스트를 다시 돌린 뒤, 무엇을 확인했고 무엇은 확인하지 못했는지 알려 줍니다. `hermes --tui`에서는 입력창 아래 카드에 목표와 다음 할 일이 보입니다.

멈추기 전에 `handoff`를 입력하면 다음 할 일이 파일에 저장됩니다. [자동 인계 메모](https://github.com/wjgoarxiv/lithermes/blob/main/docs/automatic-handoff.ko.md)는 기본값이 꺼짐입니다. `/lit-handoff auto on 60`(1에서 99 사이)을 입력하면 컨텍스트가 60% 찼을 때 메모를 쓰고, 그다음 `/compact`는 직접 실행합니다.

## 할 수 있는 일

| 입력 | 얻는 것 |
| --- | --- |
| `lit <작업>` | 실패하는 테스트, 수정, 확인, 짧은 보고 |
| `lit plan <작업>` | 글로 쓴 계획. `yes`라고 답하기 전에는 코드를 고치지 않습니다 |
| 그 계획에 `yes`, 또는 `/start-work <계획 파일>` | 묻지 않고 계획을 처리하고 보고서 하나 |
| `lit crucible` | 계획이 실패할 만한 이유 |
| `/review-work` | 검토자 다섯이 변경을 따로 읽습니다 |
| `lit now` | 지금 상황과 내가 할 일 |
| `lit now 자세히` | 최근 세션들의 전체 보드 |

계획을 실행하면 먼저 파일의 사본을 저장합니다(Git이 필요합니다). push나 배포, 비밀 읽기 같은 단계는 건너뛰고, 보고서에 그 목록과 파일을 되돌리는 명령을 함께 적습니다. 중간에 멈추면 다음 메시지를 보낼 때 이어집니다. [실행이 움직이는 방식](https://github.com/wjgoarxiv/lithermes/blob/main/docs/reference.ko.md#계획은-질문-없이-끝까지-실행됩니다) · [스킬 42개 전체](https://github.com/wjgoarxiv/lithermes/blob/main/docs/skills.ko.md)

텔레그램에서는 `/lit_loop`와 `/lit_plan`을 쓰세요. `lit` 없는 프롬프트는 작업 흐름을 시작하지 않습니다.

## 확장

LitHermes의 코어는 그 자체로 완성되어 있고, 혼자서도 제대로 돌아갑니다. 파일을 만드는 스킬 열일곱 개(발표자료, 문서, 스프레드시트, 그림, 디자인, 영상 커버, 3D 장면)는 따로 설치하는 LitFamily 확장이고, [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills)에 있습니다. 쓰는 것만 골라 LitHermes 옆에 설치하면 LitFamily를 온전히 쓸 수 있습니다. `lit`으로 발표자료를 부탁하면 Hermes가 설치할지 한 번 묻습니다. 3D 장면은 설치할 때 스킬 팩으로 더하고, 렌더링에 필요한 Blender는 직접 설치해야 합니다. [확장과 직접 설치하는 방법](https://github.com/wjgoarxiv/lithermes/blob/main/docs/skills.ko.md#wjgoarxiv-skills로-옮겨-간-스킬)

## 확인, 업데이트, 삭제

```sh
npx @litfamily/lithermes@latest doctor --offline
npx @litfamily/lithermes@latest update
npx @litfamily/lithermes@latest uninstall --yes
```

클래식 Hermes CLI를 쓰면 LitHermes가 백업을 뜬 뒤 스스로 업데이트하고, 실패하면 되돌립니다. `LITHERMES_NO_AUTO_UPDATE=1`로 끌 수 있습니다. [자세한 내용과 문제 해결](https://github.com/wjgoarxiv/lithermes/blob/main/docs/install.ko.md)

## 설치되는 위치와 쓸 수 있는 앱

위의 설치 프로그램만 쓰세요. `hermes plugins install`은 플러그인 폴더만 복사해서 스킨, 모델 경로, 업데이트가 빠지고, 복사본이 둘이면 훅이 두 번 돕니다. 앱용은 따로 없습니다. 터미널 카드는 `hermes --tui`에서 동작하고, Hermes 데스크톱 패널(desktop pane)은 만들어 두었지만 실제 앱에서는 아직 시험하지 않았습니다. 옵션은 `lithermes config`로 바꿉니다.

## 더 알아보기

- [GitHub의 README](https://github.com/wjgoarxiv/lithermes/blob/main/README_Ko-KR.md)와 [화면으로 보는 둘러보기](https://github.com/wjgoarxiv/lithermes/blob/main/docs/tour.ko.md)
- [사용 안내](https://github.com/wjgoarxiv/lithermes/blob/main/docs/guide.ko.md)와 [레퍼런스](https://github.com/wjgoarxiv/lithermes/blob/main/docs/reference.ko.md): 모든 명령과 설정, 긴 실행, 안전
- [변경 기록](https://github.com/wjgoarxiv/lithermes/blob/main/CHANGELOG.md) · [개인정보](https://github.com/wjgoarxiv/lithermes/blob/main/docs/privacy.md) · [기여](https://github.com/wjgoarxiv/lithermes/blob/main/CONTRIBUTING.md) · [보안](https://github.com/wjgoarxiv/lithermes/blob/main/SECURITY.md) · [지원](https://github.com/wjgoarxiv/lithermes/blob/main/SUPPORT.md)

MIT License. [LitFamily](https://github.com/wjgoarxiv/litfamily)의 한 제품입니다. LitHermes는 Hermes Agent를 만든 Nous Research와 제휴 관계가 없는 독립 프로젝트입니다.
