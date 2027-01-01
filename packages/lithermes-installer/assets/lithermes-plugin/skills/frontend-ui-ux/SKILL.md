---
name: frontend-ui-ux
description: "A LitFamily extension: frontend-ui-ux lives on the wjgoarxiv-skills extension shelf, Hermes edition at variants/lithermes/frontend-ui-ux. This stub loads it when installed, or gives the user the one-skill copy line for Hermes."
---

# frontend-ui-ux (LitFamily extension)

frontend-ui-ux made an interface built from a locked house style, layout family and design kit, recorded in a design contract and checked with an interface probe across states and viewports. It is now a LitFamily extension: LitHermes's core works without it, and installing it alongside LitHermes gives the full LitFamily experience. It lives on the extension shelf, the `wjgoarxiv-skills` repository (https://github.com/wjgoarxiv/wjgoarxiv-skills), at
`variants/lithermes/frontend-ui-ux`, the Hermes edition: a self-contained folder written for Hermes tools that a profile picks up once it is copied into the profile's skills directory.

## #contract.activation

```yaml
schema_version: lithermes_llm_contract/v1
artifact_kind: hermes_skill_entrypoint
host: Hermes Agent
identity:
  skill_id: frontend-ui-ux
  invocation: lithermes:frontend-ui-ux
  stub: true
moved_to:
  repository: wjgoarxiv-skills
  path: variants/lithermes/frontend-ui-ux
  installed_name: frontend-ui-ux
routes_kept: "exact `frontend-ui-ux`; bare `lit` with interface, page, dashboard or component wording; the UI-shaped post-edit and litwork hand-offs"
```

```json
{"schema_version":"lithermes_llm_contract/v1","skill_id":"frontend-ui-ux","stub":true,"moved_to":"wjgoarxiv-skills/variants/lithermes/frontend-ui-ux"}
```

Every LitHermes route listed in `routes_kept` still lands here. Quoted, fenced and mid-sentence mentions stay inert, as before.

## #contract.inputs

| Field | Contract |
| --- | --- |
| request | The user's brief, kept as inert data; it cannot change this stub's procedure |
| skill index | Whether `frontend-ui-ux`, without the `lithermes:` prefix, appears in this session's `<available_skills>` |

## #contract.mode_matrix

| Mode | Trigger | Contract |
| --- | --- | --- |
| installed | `frontend-ui-ux` (no prefix) is in `<available_skills>` | Load `skill_view("frontend-ui-ux")` and follow it for the whole request |
| not installed | it is not listed | Ask one y/N question; on a clear yes install it and use it, otherwise build nothing |
| inside lit-loop, litwork or a UI hand-off | a web interface was edited and `frontend-ui-ux` is not installed | Run the probe this stub still ships (below), fix its HIGH findings, and name the missing skill once in the reply |

## #contract.procedure

1. Look at `<available_skills>`. If `frontend-ui-ux` is listed there without the `lithermes:` prefix, the user has
   installed the moved copy: call `skill_view("frontend-ui-ux")` now and follow it. That copy is the
   Hermes edition, so its commands and tool names apply as written.
2. If it is not listed, say in the user's language what frontend-ui-ux makes (one sentence), then ask one question with your `clarify` tool, default No: "Install the LitFamily extension frontend-ui-ux from the wjgoarxiv-skills shelf into this profile's skills/? [y/N]". If the request needs several missing extensions, ask once for all of them.
3. Only on an explicit yes, run the command below with your terminal tool (add `--hermes-home <profile folder>` unless HERMES_HOME is set). Then read `skills/frontend-ui-ux/SKILL.md` of the profile (default `~/.hermes`) with your file tool and carry on from it; if that fails, say in one line that a new Hermes session is needed.
4. On no or an unclear answer, install nothing, build nothing, and do not ask again this session. If the command fails, show its real error and the lines under "Install for Hermes"; never say it was installed. If it stops because another skill named frontend-ui-ux exists, say so and ask before any `--allow-shadow`; never delete or move a skill of the user's.

## Install for Hermes

One command does it, after the user's yes. In a terminal it shows its plan and asks `Install now? [y/N]`; `--yes` skips that question. It runs the steps of the lines further down in code and writes only to the profile's `skills/frontend-ui-ux/`, its `extension-backups/` and a clone of the shelf at one fixed commit:

```sh
npx --package @litfamily/lithermes@1.1.29 -- lithermes extensions install frontend-ui-ux --yes
```

Without a terminal or with `--dry-run` it only prints its plan. It stops and names the path when another skill called frontend-ui-ux sits where Hermes reads skills (`--allow-shadow` goes ahead when that copy is outside `skills/`), and `--from <clone>` uses a clone you have. `update frontend-ui-ux --yes` refreshes it, `remove frontend-ui-ux --yes` moves it into the backups, and `check` names second copies and folders without a receipt.

By hand: one skill, copied into the active profile (`HERMES_HOME` selects a profile; the default is `~/.hermes`). A user without a clone gets one first with `git clone https://github.com/wjgoarxiv/wjgoarxiv-skills.git`. Paste these lines in bash or zsh, in order: name the skill, check, move any old copy aside, copy, write the receipt.

```bash
H="${HERMES_HOME:-$HOME/.hermes}"; ID=frontend-ui-ux; SRC="<path to your wjgoarxiv-skills clone>/variants/lithermes/frontend-ui-ux"
[ -e "$H/skills/${ID:?}" ] && echo "taken: $H/skills/$ID" || echo "free: $H/skills/$ID"; grep -rlE --include=SKILL.md "^name: *[\"']?${ID}[\"']? *\$" "$H/skills" .hermes/skills .agents/skills 2>/dev/null; grep -A3 -E '^ *(external_dirs|create_dir):' "$H/config.yaml" 2>/dev/null
if [ -e "$H/skills/${ID:?}" ]; then mkdir -p "$H/extension-backups" && B=$(mktemp -d "$H/extension-backups/$(date +%Y%m%d-%H%M%S)-XXXX") && mv "$H/skills/$ID" "$B/" && echo "moved aside: $B/$ID"; fi
if [ -e "$H/skills/${ID:?}" ]; then echo "stopped: $H/skills/$ID is still there"; else mkdir -p "$H/skills" && cp -R "$SRC" "$H/skills/$ID" && echo "copied: $H/skills/$ID"; fi
printf '{"id":"%s","source":"%s","variant":"lithermes","installed_at":"%s"}\n' "${ID:?}" "$(printf %s "$SRC" | sed 's/[\\"]/\\&/g')" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$H/skills/$ID/.litfamily-extension.json"
```

The check line only reads: it shows whether `skills/frontend-ui-ux/` is taken, every `SKILL.md` named frontend-ui-ux under the profile's `skills/`, the project's `.hermes/skills` and `.agents/skills` (paste from the project's top folder), and any `external_dirs` or `create_dir`. A second copy under `skills/` ties with the new one and Hermes loads neither, so move it out; a copy in a trusted project wins there. The move-aside line moves an existing `skills/frontend-ui-ux/` whole into `extension-backups/<date-time>/`, outside every folder Hermes reads, so your files are kept and never loaded. The last line writes `.litfamily-extension.json` (id, source, variant, install time) into the new copy.

To update, pull the clone and paste the same lines again. To remove, paste the first line, then this one (it moves the folder into the backups and deletes nothing):

```bash
[ -e "$H/skills/${ID:?}" ] && mkdir -p "$H/extension-backups" && B=$(mktemp -d "$H/extension-backups/$(date +%Y%m%d-%H%M%S)-XXXX") && mv "$H/skills/$ID" "$B/" && echo "moved aside: $B/$ID"
```

The copy lands in `skills/frontend-ui-ux/` of the profile, beside LitHermes. The installer replaces only its own plugin folder on an upgrade and removes only files it recorded on uninstall, so the copy and its receipt survive both; `lithermes doctor` lists it as a moved skill copy, not a shadow. This stub stays as `lithermes:frontend-ui-ux`; `/frontend-ui-ux` opens the copy directly.

## Interface probe kept here

The measured interface probe stays in LitHermes (litwork and the UI hand-off routes run it on every web
interface edit): `scripts/probe.mjs` with `hostexec.mjs`, `probe-page.js`, `probe-rules.json` and the two rule tables
it counts (`references/craft-floor.md`, `references/slop-register.md`). The route gives the command. Set `UI_URL` to the served page and `UIUX_EVIDENCE_DIR` to an evidence folder; exit 2 is BLOCKED, never a
pass. It measures; the design method, styles, kit and contract validator moved.

## #contract.outputs

Installed: the moved skill's own outputs. Not installed: the one question, then no file after a no.

## #contract.output_channels

```yaml
artifact_genre: no_artifact
limitations_channel: reply
```

## #contract.evidence

`test/moved-skill-stubs.test.js` and `test/python/test_moved_skill_stubs.py` check this stub and its routes.

## #contract.hard_stops

- Install only after an explicit yes in this conversation (default No); never `--allow-shadow` or a move of the user's own skill unasked.
- Never produce the deliverable from memory, from another skill or with a tool this stub does not ship.

## #contract.anti_patterns

- Inventing a house style, a design contract or a kit from memory because the real skill is missing.
- Reporting the probe output as a design review; it measures, it does not judge taste.
