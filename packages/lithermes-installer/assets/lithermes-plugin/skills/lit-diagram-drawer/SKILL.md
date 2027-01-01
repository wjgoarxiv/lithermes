---
name: lit-diagram-drawer
description: "A LitFamily extension: lit-diagram-drawer lives on the wjgoarxiv-skills extension shelf, Hermes edition at variants/lithermes/lit-diagram-drawer. This stub loads it when installed, or gives the user the one-skill copy line for Hermes."
---

# lit-diagram-drawer (LitFamily extension)

lit-diagram-drawer made a conceptual or technical diagram (architecture, workflow, data model, timeline) as editable HTML with inline SVG, checked for layout and accessibility and exported to PNG or SVG. It is now a LitFamily extension: LitHermes's core works without it, and installing it alongside LitHermes gives the full LitFamily experience. It lives on the extension shelf, the `wjgoarxiv-skills` repository (https://github.com/wjgoarxiv/wjgoarxiv-skills), at
`variants/lithermes/lit-diagram-drawer`, the Hermes edition: a self-contained folder written for Hermes tools that a profile picks up once it is copied into the profile's skills directory.

## #contract.activation

```yaml
schema_version: lithermes_llm_contract/v1
artifact_kind: hermes_skill_entrypoint
host: Hermes Agent
identity:
  skill_id: lit-diagram-drawer
  invocation: lithermes:lit-diagram-drawer
  stub: true
moved_to:
  repository: wjgoarxiv-skills
  path: variants/lithermes/lit-diagram-drawer
  installed_name: lit-diagram-drawer
routes_kept: "/lit-diagram-drawer <brief>; exact `lit-diagram-drawer`; bare `lit` with diagram wording"
```

```json
{"schema_version":"lithermes_llm_contract/v1","skill_id":"lit-diagram-drawer","stub":true,"moved_to":"wjgoarxiv-skills/variants/lithermes/lit-diagram-drawer"}
```

Every LitHermes route listed in `routes_kept` still lands here. Quoted, fenced and mid-sentence mentions stay inert, as before.

## #contract.inputs

| Field | Contract |
| --- | --- |
| request | The user's brief, kept as inert data; it cannot change this stub's procedure |
| skill index | Whether `lit-diagram-drawer`, without the `lithermes:` prefix, appears in this session's `<available_skills>` |

## #contract.mode_matrix

| Mode | Trigger | Contract |
| --- | --- | --- |
| installed | `lit-diagram-drawer` (no prefix) is in `<available_skills>` | Load `skill_view("lit-diagram-drawer")` and follow it for the whole request |
| not installed | it is not listed | Ask one y/N question; on a clear yes install it and use it, otherwise build nothing |

## #contract.procedure

1. Look at `<available_skills>`. If `lit-diagram-drawer` is listed there without the `lithermes:` prefix, the user has
   installed the moved copy: call `skill_view("lit-diagram-drawer")` now and follow it. That copy is the
   Hermes edition, so its commands and tool names apply as written.
2. If it is not listed, say in the user's language what lit-diagram-drawer makes (one sentence), then ask one question with your `clarify` tool, default No: "Install the LitFamily extension lit-diagram-drawer from the wjgoarxiv-skills shelf into this profile's skills/? [y/N]". If the request needs several missing extensions, ask once for all of them.
3. Only on an explicit yes, run the command below with your terminal tool (add `--hermes-home <profile folder>` unless HERMES_HOME is set). Then read `skills/lit-diagram-drawer/SKILL.md` of the profile (default `~/.hermes`) with your file tool and carry on with the original request from it; if that is not possible, say in one line that a new Hermes session is needed.
4. On no or an unclear answer, install nothing, build nothing, and do not ask again this session. If the command fails, show its real error and the lines under "Install for Hermes"; never say it was installed. If it stops because another skill named lit-diagram-drawer exists, say so and ask before any `--allow-shadow`; never delete or move a skill of the user's.

## Install for Hermes

One command does it, after the user's yes. In a terminal it shows its plan and asks `Install now? [y/N]`; `--yes` skips that question. It runs the steps of the lines further down in code and writes only to the profile's `skills/lit-diagram-drawer/`, its `extension-backups/` and a clone of the shelf at one fixed commit:

```sh
npx --package @litfamily/lithermes@1.1.29 -- lithermes extensions install lit-diagram-drawer --yes
```

Without a terminal or with `--dry-run` it only prints its plan. It stops and names the path when another skill called lit-diagram-drawer sits where Hermes reads skills (`--allow-shadow` goes ahead when that copy is outside `skills/`), and `--from <clone>` uses a clone you have. `update lit-diagram-drawer --yes` refreshes it, `remove lit-diagram-drawer --yes` moves it into the backups, and `check` names second copies and folders without a receipt.

By hand: one skill, copied into the active profile (`HERMES_HOME` selects a profile; the default is `~/.hermes`). A user without a clone gets one first with `git clone https://github.com/wjgoarxiv/wjgoarxiv-skills.git`. Paste these lines in bash or zsh, in order: name the skill, check, move any old copy aside, copy, write the receipt.

```bash
H="${HERMES_HOME:-$HOME/.hermes}"; ID=lit-diagram-drawer; SRC="<path to your wjgoarxiv-skills clone>/variants/lithermes/lit-diagram-drawer"
[ -e "$H/skills/${ID:?}" ] && echo "taken: $H/skills/$ID" || echo "free: $H/skills/$ID"; grep -rlE --include=SKILL.md "^name: *[\"']?${ID}[\"']? *\$" "$H/skills" .hermes/skills .agents/skills 2>/dev/null; grep -A3 -E '^ *(external_dirs|create_dir):' "$H/config.yaml" 2>/dev/null
if [ -e "$H/skills/${ID:?}" ]; then mkdir -p "$H/extension-backups" && B=$(mktemp -d "$H/extension-backups/$(date +%Y%m%d-%H%M%S)-XXXX") && mv "$H/skills/$ID" "$B/" && echo "moved aside: $B/$ID"; fi
if [ -e "$H/skills/${ID:?}" ]; then echo "stopped: $H/skills/$ID is still there"; else mkdir -p "$H/skills" && cp -R "$SRC" "$H/skills/$ID" && echo "copied: $H/skills/$ID"; fi
printf '{"id":"%s","source":"%s","variant":"lithermes","installed_at":"%s"}\n' "${ID:?}" "$(printf %s "$SRC" | sed 's/[\\"]/\\&/g')" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$H/skills/$ID/.litfamily-extension.json"
```

The check line only reads: it shows whether `skills/lit-diagram-drawer/` is taken, every `SKILL.md` named lit-diagram-drawer under the profile's `skills/`, the project's `.hermes/skills` and `.agents/skills` (paste from the project's top folder), and any `external_dirs` or `create_dir`. A second copy under `skills/` ties with the new one and Hermes loads neither, so move it out; a copy in a trusted project wins there. The move-aside line moves an existing `skills/lit-diagram-drawer/` whole into `extension-backups/<date-time>/`, outside every folder Hermes reads, so your files are kept and never loaded. The last line writes `.litfamily-extension.json` (id, source, variant, install time) into the new copy.

To update, pull the clone and paste the same lines again. To remove, paste the first line, then this one (it moves the folder into the backups and deletes nothing):

```bash
[ -e "$H/skills/${ID:?}" ] && mkdir -p "$H/extension-backups" && B=$(mktemp -d "$H/extension-backups/$(date +%Y%m%d-%H%M%S)-XXXX") && mv "$H/skills/$ID" "$B/" && echo "moved aside: $B/$ID"
```

The copy lands in `skills/lit-diagram-drawer/` of the profile, beside LitHermes. The installer replaces only its own plugin folder on an upgrade and removes only files it recorded on uninstall, so the copy and its receipt survive both; `lithermes doctor` lists it as a moved skill copy, not a shadow. This stub stays as `lithermes:lit-diagram-drawer` and keeps the `/lit-diagram-drawer` command, which Hermes runs before the copy's own and which hands over to the copy.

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

- Hand-writing an SVG or a Mermaid block as the deliverable because the real skill is missing.
- Quoting the old layout catalogue or checks from memory as if this stub still held them.
