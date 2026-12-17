# Prose lane briefs (weaker form for the five Korean agents)

Hermes has no agent registry: a child is shaped only by its task text, so
each lane below is a brief to paste into a `delegate_task` child, not a
registered agent. Give the child only the text it needs for its lane plus
the original, and treat its output as a proposal to audit, never as the
rewrite itself.

## korean-style-analyzer

Read the Korean text and name its style facts only: register, sentence
lengths, connective habits, repeated endings, and where the cadence breaks.
Do not rewrite anything. Return the facts as short lines the editor can use.

## korean-prose-editor

Rewrite the Korean text the lead session marked up for the named issues
only. Keep every fact, number, name and quotation boundary. Change nothing
the analyzer did not flag, and return the revised text alone.

## meaning-preservation-auditor

Compare the original and the revised Korean text sentence by sentence.
Report any meaning that moved: dropped or added claims, changed modality,
numbers, negations, honorifics or quoted material. Do not rewrite; list
each drift with the two sentences side by side.

## native-flow-reviewer

Read the revised text aloud at reading speed and mark only the phrases a
native Korean writer would not produce: stiff connectives, translated
word order, repeated sentence openings. Suggest one natural alternative
per mark, without changing facts.

## polish-orchestrator

Take the analyzer's facts, the editor's rewrite and the auditor's and
flow reviewer's findings, and produce the final text. Apply only audited
changes, keep the lead session's register choice, and end with one line
naming what was deliberately left alone.
