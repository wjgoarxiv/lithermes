# 자동 핸드오프

[← README로 돌아가기](../README_Ko-KR.md) · [English](./automatic-handoff.md)

긴 세션은 모델의 컨텍스트 창을 채우고, 창이 차면 Hermes가 대화를 압축하면서 오래된 세부 내용이 사라집니다. 자동 핸드오프는 그 전에 모델이 핸드오프를 쓰게 하고, 압축이 끝나면 그 내용을 다시 불러옵니다. 기본값은 꺼짐이고, 퍼센트는 직접 정합니다. LitHermes에는 내장 기본값이 없습니다.

세션 안에서 원하는 퍼센트로 켜세요.

```
/lit-handoff auto on 60
```

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/handoff/auto-handoff-switch-dark.webp" /><img src="./assets/handoff/auto-handoff-switch-light.webp" width="960" alt="demo — hermes라는 제목의 터미널 카드. &quot;/lit-handoff auto on 60&quot;에 &quot;Automatic handoff is ON at 60%. Once a model call passes 60% of the context window, your next message carries a request to write a handoff, and you then run /compact. It starts with your next message.&quot; 그리고 &quot;Hermes' own compaction point is about 64% of the window, above yours.&quot;라고 답합니다. &quot;/lit-handoff auto status&quot;를 입력하면 &quot;Automatic handoff: ON at 60% (percent from your saved setting)&quot;, &quot;Last reading in this session: 41% (164,000 of 400,000 tokens)&quot; 그리고 &quot;Hermes' own compaction point is about 64% of the window, above yours.&quot;가 나옵니다. 마지막으로 &quot;/lit-handoff auto off&quot;에는 &quot;Automatic handoff is off. Your last percent, 60%, is remembered for the next time you turn it on.&quot;라고 답합니다." /></picture></p>

이후 모델 호출 한 번이 컨텍스트 창의 60%를 넘게 쓰면, 다음 메시지에 lit-handoff 절차로 핸드오프를 쓰라는 짧은 요청이 붙습니다. 모델은 파일을 저장하고 한 줄로 알려 줍니다. `Handoff saved. Run /compact now.` (Hermes 0.17에서는 명령이 `/compress`입니다.) 압축한 뒤 첫 메시지에는 그 핸드오프의 요약이 붙어서, 작업이 멈춘 곳에서 이어집니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/handoff/auto-handoff-turn-dark.webp" /><img src="./assets/handoff/auto-handoff-turn-light.webp" width="960" alt="Hermes 세션이 열린 터미널. 직전 모델 호출이 창의 61%를 써서 정해 둔 60%를 넘긴 상태입니다. &quot;add the CSV export to the reports page&quot;라는 메시지에 &quot;Handoff saved. Run /compact now.&quot;라는 답이 오고 작업이 이어집니다. 사용자가 &quot;/compact&quot;를 입력하고, 압축 뒤 다음 메시지 &quot;carry on with the CSV export&quot;와 함께 핸드오프가 다시 들어옵니다." /></picture></p>

Hermes에서 플러그인이 할 수 있는 일은 지켜보고 요청하는 것까지이고, 압축은 사용자나 Hermes만 시작할 수 있습니다. 네 단계와 각 단계를 맡는 쪽은 다음과 같습니다.

| 단계 | Hermes에서 맡는 쪽 |
|---|---|
| 컨텍스트가 얼마나 찼는지 재기 | 자동입니다. LitHermes가 모델 호출마다 토큰 수를 읽습니다. |
| 모델에게 핸드오프 요청하기 | 퍼센트를 넘긴 뒤 첫 메시지에 자동으로 요청합니다. 요청을 따르는 것은 모델의 몫입니다. |
| 대화 압축하기 | 사용자가 `/compact`를 실행하거나 Hermes가 자체 기준으로 압축합니다. Hermes에서는 플러그인이 압축을 시작할 수 없습니다. |
| 핸드오프 다시 불러오기 | 압축 뒤 첫 메시지에 자동으로 불러옵니다. 이 세션의 ID가 들어 있고 요청 뒤에 쓴 파일만 불러오며, 그런 파일이 없으면 불러올 것이 없었다고 알려 줍니다. |

### start-work 실행이나 lit-loop 목표가 진행 중일 때

컨텍스트가 찼다고 실행이 멈추면 안 됩니다. 세션에 start-work 실행이나 진행 중인 lit-loop 목표가 있으면, 요청은 핸드오프를 쓴 다음 현재 행을 바로 이어 가라고 합니다. Hermes는 진행 중인 턴 안에서 자체 기준으로 압축하고, 그 턴은 알아서 계속됩니다. 이때 보이는 줄은 `Handoff saved. LitHermes cannot start compaction; Hermes compacts on its own threshold, and after a /compact the start-work run resumes by itself.`입니다.

턴 사이에 직접 `/compact`를 실행하면 다음 턴을 시작할 것이 없으므로, LitHermes가 `PluginContext.inject_message`(Hermes 0.21 이상)로 `Read <handoff> and continue the current row` 턴 하나를 Hermes에 요청합니다. 기준을 넘을 때마다 한 번, 직접 시작한 압축 뒤에만, 실행이나 목표가 진행 중일 때만 요청합니다. 기본 `hermes` CLI는 이 턴을 받습니다. TUI, 데스크톱 앱, 메시징 게이트웨이는 설정에 `plugins.entries.lithermes.allow_gateway_injection: true`가 있을 때만 플러그인의 턴을 받으며, LitHermes는 이 설정을 대신 켜지 않습니다. 설정이 없으면 표시되는 줄이 `type continue`와 그 이유를 알려 주고, 압축 뒤 알림도 같은 내용을 말합니다. `hermes lithermes status`와 `doctor`는 이 내용을 `Resume after compaction:` 줄로 출력합니다.

설정은 다음 스위치로 합니다.

- `/lit-handoff auto on <percent>`는 1에서 99 사이의 정수 퍼센트로 켭니다. 숫자를 빼면 마지막으로 고른 값을 다시 쓰고, 고른 적이 없으면 숫자를 물어봅니다.
- `/lit-handoff auto on <percent> compact`는 같은 방식으로 켜고, Hermes가 플러그인에게 압축을 시작하는 호출을 주지 않으므로 `/compact`를 실행하라는 안내는 그대로 남는다고 분명히 말해 줍니다. 퍼센트 없이 `on compact`만 쓰면 아무것도 바꾸지 않습니다.
- `/lit-handoff auto off`는 끄고, 다음에 켤 때를 위해 퍼센트를 기억해 둡니다.
- `lithermes install`은 퍼센트를 한 번 묻습니다. 끔부터 99까지의 다이얼이고, 왼쪽과 오른쪽은 5씩, 위와 아래는 1씩 움직이며, 숫자를 입력해 값을 정하고, `o`는 끄고, Enter는 지금 설정을 그대로 둡니다. 스크립트에서는 `lithermes install --auto-handoff 40`(또는 `--auto-handoff off`)으로 답합니다. 둘 다 위 명령들이 쓰는 저장 설정에 기록하므로, 그 Hermes 프로필의 모든 프로젝트에서 같은 값이 쓰이고, 나중에는 `lithermes config autoHandoff <percent|off>`로 바꿉니다. `--yes`, `--json`, `--dry-run`, CI, 터미널 없는 실행은 묻지 않고 설정도 바꾸지 않으며, `uninstall`은 다른 저장 설정처럼 이 값도 그대로 둡니다. 고른 퍼센트가 Hermes가 스스로 압축하는 시점과 같거나 높으면 다이얼이 경고합니다.
- `/lit-handoff auto status`는 켜져 있는지, 이 세션의 최근 측정값, Hermes 자체 압축 시점과의 비교를 보여 줍니다.
- `LITHERMES_AUTO_HANDOFF=1`과 `LITHERMES_AUTO_HANDOFF_PERCENT=60`을 함께 설정하면 Hermes를 실행하는 환경에서 같은 설정을 할 수 있어, 셸 프로필에 넣기 좋습니다. 환경 변수가 명령보다 우선합니다. 앞의 변수가 `1`이 아닌 값이면 꺼진 채로 있고, 퍼센트가 1에서 99 사이의 정수가 아니어도 꺼진 채로 있으며 `hermes lithermes doctor`에 경고가 뜹니다.

퍼센트는 Hermes가 스스로 압축하는 시점보다 낮게 고르세요. 최신 Hermes에서는 기본값이 창의 절반쯤이고, 512K 토큰보다 작은 창에서는 75%로 올라가며, Hermes 설정에 상한이 있으면 고정 토큰 수로 내려갑니다. 고른 퍼센트가 그 시점과 같거나 높으면 Hermes가 먼저 압축해서 핸드오프가 쓰이지 않습니다. `hermes lithermes doctor`와 `/lit-handoff auto status`가 둘을 비교해서 경고합니다.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/handoff/auto-handoff-shell-dark.webp" /><img src="./assets/handoff/auto-handoff-shell-light.webp" width="960" alt="demo — zsh라는 제목의 터미널 카드. &quot;export LITHERMES_AUTO_HANDOFF=1 LITHERMES_AUTO_HANDOFF_PERCENT=60&quot; 다음에 &quot;hermes lithermes status | grep 'Automatic handoff'&quot;는 &quot;Automatic handoff: on at 60%&quot;를, &quot;hermes lithermes doctor | grep 'Automatic handoff'&quot;는 &quot;[OK] Automatic handoff: on at 60% (Hermes compacts at about 64% of the window)&quot;를 출력합니다." /></picture></p>

요청은 퍼센트를 넘을 때마다 한 번만 나가고, 도구를 실행하는 중이나 도우미 에이전트에게는 가지 않습니다. LitHermes가 저장하는 것은 스위치와 마지막 퍼센트뿐이며, `~/.hermes/lithermes/auto-handoff.json`에 들어가 어느 프로젝트에서든 같은 설정을 씁니다. 핸드오프 자체는 프로젝트의 평소 `HANDOFF.md`(또는 `.handoff/HANDOFF.md`)입니다.

## 압축 전에 조용히 남기는 저장

위의 요청과 별개로 LitHermes는 작은 저장을 스스로 남기며, 이것은 끄지 않는 한 켜져 있습니다. 플러그인은 Hermes의 압축 도중에 끼어들 수 없어서 조금 일찍 저장합니다. 컨텍스트가 창의 40% 이상인 채로 턴이 끝나면, LitHermes가 이미 알고 있는 내용(열려 있는 start-work 계획과 지금 할 행, litgoal 카드, 마지막 요청과 답)으로 프로젝트의 `.hermes/lithermes/handoff/auto-<session>.md`를 씁니다. 모델 호출은 없고, 파일은 민감한 값을 가리고 크기를 제한합니다. Hermes가 압축한 뒤 첫 메시지에 이 파일의 짧은 요약이 한 번 실려서, 모델이 작업이 어디까지 왔는지 알 수 있습니다.

- `/lit-handoff auto save off`로 끄고 `/lit-handoff auto save on`으로 다시 켭니다. `/lit-handoff auto status`가 지금 상태를 보여 줍니다.
- `LITHERMES_HANDOFF_SAVE=0`(또는 `1`)으로 환경에서도 같은 설정을 할 수 있고, 명령보다 우선합니다.
- 도우미 에이전트와 cron 실행은 저장하지 않습니다. 어느 턴도 40%에 닿기 전에 압축되면 불러올 것이 없습니다.
