<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/cover-motion-still.webp" /><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/cover-motion.webp" width="100%" alt="LitFamily 모션 커버: 노을빛 터미널 화면입니다. LitHermes의 모서리가 둥근 목표 카드가 단계 지도, 증명 게이지, 목표, 실행 기록, 게이트와 함께 화면을 두르고, 가운데는 픽셀 글자 LITFAMILY와 줄무늬 해가 채우며, 여덟 제품 이름 줄에서 LITHERMES가 켜지고, 아래에서는 Hermes 프롬프트에 요청이 입력됩니다." /></picture></p>

<p align="center">
<a href="#설치"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/badge-version.svg" alt="1.1.25" /></a>
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/LICENSE"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/badge-license.svg" alt="MIT license" /></a>
</p>

<p align="center">
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/docs/guide.ko.md"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/lucide-book-open.svg" width="16" alt="" /> 안내</a> &nbsp;
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/LICENSE"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/lucide-shield-check.svg" width="16" alt="" /> MIT</a>
</p>

# LitHermes

**Keep the work lit.**

LitHermes는 [Hermes Agent](https://github.com/NousResearch/hermes-agent)에 붙여 쓰는 추가 기능입니다. Hermes가 "다 됐어요"라고 말하기 전에 자기 작업을 직접 확인하게 하고, 다음 세션이 멈춘 자리에서 바로 시작하도록 기록을 남깁니다.

Hermes에게 기능 하나를 맡기면 코드를 쓰고 끝났다고 말합니다. 그런데 다음 날 보면 테스트는 한 번도 돌지 않았고, 새 세션을 열면 프로젝트 설명을 처음부터 다시 해야 합니다. LitHermes가 있으면 같은 요청에 `lit`만 붙이면 됩니다. Hermes는 이 작업에서 "끝났다"가 무슨 뜻인지부터 적고, 실패하는 테스트를 추가해 통과시킨 다음, 무엇을 확인했고 무엇은 확인하지 못했는지 알려 줍니다.

**[GitHub의 README와 문서](https://github.com/wjgoarxiv/lithermes/blob/main/README_Ko-KR.md)** · [English](https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/README.md)

## 설치

Hermes Agent 0.21.3 이상과 Node.js 18 이상, 그리고 Hermes 홈(기본 `~/.hermes`)에 쓸 권한이 필요합니다. Hermes에 내장된 Python은 3.10 이상이어야 합니다.

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-style
```

플러그인을 Hermes 홈에 복사하고 켜 두며, 중간에 묻지 않습니다. `--yes --no-style`을 빼면 모델과 스킨 등을 카드 한 장씩 고를 수 있고, 그 자리에 `--dry-run`을 넣으면 아무것도 바꾸지 않고 미리 볼 수 있습니다. 다른 옵션은 [설치 문서](https://github.com/wjgoarxiv/lithermes/blob/main/docs/install.ko.md)에 있습니다.

## 첫 작업

Hermes CLI 또는 gateway를 다시 시작한 뒤 이렇게 입력하세요.

```text
lit src/dates.py의 날짜 파싱 버그를 테스트와 함께 고쳐줘
```

응답 첫 줄에 `🔥 **LIT IGNITED · <discipline>** 🔥`가 나오면 lit 작업이 시작된 것입니다. `hermes --tui`에서는 입력창 아래 카드에 목표와 다음 할 일이 보입니다. 오늘 일을 접을 때 `/lit-handoff`를 실행하면 같은 프로젝트의 다음 세션이 그 기록을 읽고 이어 갑니다. [자동 핸드오프](https://github.com/wjgoarxiv/lithermes/blob/main/docs/automatic-handoff.ko.md)는 기본값이 꺼짐이고, `/lit-handoff auto on 60`(1에서 99 사이의 정수)을 켜 두면 `/compact` 전에 인계 기록을 먼저 요청합니다.

## 할 수 있는 일

| 입력 | 얻는 것 |
| --- | --- |
| `lit <작업>` | 실패하는 테스트, 수정, 확인, 짧은 보고 |
| `lit plan <작업>` | 글로 쓴 계획. `yes`라고 답하기 전에는 코드를 고치지 않습니다 |
| `lit crucible` | 계획이 실패할 만한 이유, 또는 실행 중이라면 계속·수정·중단 판단 |
| 그 계획에 `yes`, 또는 `/start-work <계획 파일>` | 묻지 않고 끝까지 실행하고 보고 하나 |
| `/review-work` | 검토자 다섯이 변경을 따로 읽습니다 |
| `/lit-handoff` | 결과와 다음 할 일을 파일로 저장 |
| `lit now` | 지금 상황과 내가 할 일. 새 세션에서는 최근 세션들을 모은 카드 |
| `lit now 자세히` | 최근 세션들의 전체 보드 |

계획 실행은 되돌릴 지점을 먼저 저장하고, push나 배포, 비밀 읽기처럼 대신 하면 안 되는 단계는 건너뜁니다. 그 목록과 되돌리는 명령은 보고에 나옵니다. [실행이 움직이는 방식](https://github.com/wjgoarxiv/lithermes/blob/main/docs/reference.ko.md#계획은-질문-없이-끝까지-실행됩니다) · [스킬 42개 전체](https://github.com/wjgoarxiv/lithermes/blob/main/docs/skills.ko.md)

Telegram gateway에서는 `/lit_loop`와 `/lit_plan`을 쓰세요. `lit` 없는 프롬프트는 작업 흐름을 시작하지 않습니다.

## 확장

LitHermes의 코어는 그 자체로 완성되어 있고, 혼자서도 제대로 돌아갑니다. 파일을 만드는 스킬 열일곱 개(발표자료, 문서, 스프레드시트, 그림, 디자인, 영상 커버, 3D 장면)는 따로 설치하는 LitFamily 확장이고, [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills)에 있습니다. 쓰는 것만 골라 LitHermes 옆에 설치하면 LitFamily를 온전히 쓸 수 있습니다. `lit`으로 발표자료를 부탁하면 Hermes가 설치할지 한 번 묻고, 예라고 하면 설치해서 만들어 줍니다. 3D 장면은 `install` 끝의 확장 묶음 질문(기본값은 아니오)으로 더하고, 렌더링에는 Blender가 필요하며 묶음이 설치해 주지는 않습니다. [확장과 직접 설치하는 방법](https://github.com/wjgoarxiv/lithermes/blob/main/docs/skills.ko.md#wjgoarxiv-skills로-옮겨-간-스킬)

## 확인, 업데이트, 삭제

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --offline
npx --yes --package @litfamily/lithermes@latest -- lithermes update
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes
```

LitHermes는 백업을 뜬 뒤 스스로 업데이트하고, 실패하면 되돌립니다. `LITHERMES_NO_AUTO_UPDATE=1`로 끌 수 있습니다. 자세한 내용과 문제 해결은 [설치 문서](https://github.com/wjgoarxiv/lithermes/blob/main/docs/install.ko.md)에 있습니다.

## 설치되는 위치와 쓸 수 있는 앱

위의 설치 프로그램만 쓰세요. `hermes plugins install`은 플러그인 폴더만 복사해서 스킨, 모델 경로, 업데이트가 빠지고, 복사본이 둘이면 훅이 두 번 돕니다. 앱용은 따로 없습니다. 터미널 카드는 `hermes --tui`에서 동작하고, Hermes 데스크톱 패널(desktop pane)은 만들어 두었지만 실제 앱에서는 아직 시험하지 않았습니다. 옵션은 `lithermes config`로 바꿉니다.

## 더 알아보기

- [GitHub의 README](https://github.com/wjgoarxiv/lithermes/blob/main/README_Ko-KR.md)와 [화면으로 보는 둘러보기](https://github.com/wjgoarxiv/lithermes/blob/main/docs/tour.ko.md)
- [사용 안내](https://github.com/wjgoarxiv/lithermes/blob/main/docs/guide.ko.md)와 [레퍼런스](https://github.com/wjgoarxiv/lithermes/blob/main/docs/reference.ko.md): 모든 명령과 설정, 긴 실행, 안전
- [변경 기록](https://github.com/wjgoarxiv/lithermes/blob/main/CHANGELOG.md) · [개인정보](https://github.com/wjgoarxiv/lithermes/blob/main/docs/privacy.md) · [기여](https://github.com/wjgoarxiv/lithermes/blob/main/CONTRIBUTING.md) · [보안](https://github.com/wjgoarxiv/lithermes/blob/main/SECURITY.md) · [지원](https://github.com/wjgoarxiv/lithermes/blob/main/SUPPORT.md)

MIT License. [LitFamily](https://github.com/wjgoarxiv/litfamily)의 한 제품입니다.
