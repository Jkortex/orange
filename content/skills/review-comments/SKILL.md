---
title: "Write review comments"
date: 2026-12-21
name: "review-comments"
version: "1.0.0"
author: "Orange"
category: "code-review"
description: "Turn review findings into objective, specific, outcome-focused comments with signals and Request + Rationale + Result. Use when drafting, rewriting, or tone-checking PR review comments."
tags:
  - "code-review"
  - "agent-skills"
---

# Write review comments

Goal: the author knows what to change, what done looks like, and why, without feeling attacked.

Language: write state files and user-facing artifacts in English; chat replies may use the user's language. Keep code, commands, identifiers, and quoted errors unchanged.

Detailed rules, examples, and tone research: [comment-patterns.md](/skills/code-review-harness/references/comment-patterns).

## Boundaries

Responsible for:

- Choosing a comment signal
- Rewriting findings as Request + Rationale + Result
- Adjusting tone
- Deduplicating, sorting, and limiting volume
- Adding genuine praise

Not responsible for:

- Discovering new issues (`review-diff`)
- Final verdict (`review-report`)
- Posting comments (requires human approval)

## Choose a signal

| Signal | Use | Blocking |
|---|---|---|
| `needs change:` | Small change | Yes |
| `needs rework:` | Large change/refactor; move offline | Yes |
| `align:` | Violates team convention | Yes |
| `levelup:` | Improvement, not required now | No |
| `nitpick:` | Pure preference | Never |

Use one system per team and define it in the team review agreement. Do not mix signals, MoSCoW (Must / Should / Could / Won't), and Conventional Comments.

## Write Request + Rationale + Result

Each comment contains:

1. **Request**: what to do, starting with a verb: rename / remove / move / replace / consolidate / fix.
2. **Rationale**: why, citing ticket, convention, test, reproduction, or precedent.
3. **Result**: what done looks like, so the author knows when to stop.

## Tone

1. Replace `you` with `we`.
2. Ask, do not command.
3. If emotions rise, step away for five minutes before writing; if still deadlocked, bring in a third person.

## Objectivity check

If the only reason is "I would write it differently" and you cannot explain the objective benefit, do not raise it.

When unsure whether a defect exists, ask a `question:` and upgrade to `needs change:` only if the answer confirms it.

## Volume and ordering

- Keep 10–15 comments; keep only high-value items beyond that.
- Blocking first; sort by file and line.
- Merge similar comments; one representative location plus impact scope.
- One problem per comment; multiple problems cannot be actioned.
- Put a repeated architectural point once in the report summary, not on every file.
- Leave formatting, spacing, and debug leftovers to tools.

## Praise

Find at least one genuine praise; skip if none. Never fake praise.

## Output

Write or refine each comment in `.review/<id>/findings.md` using the finding format:

- Signal and file:line in the finding heading
- Observation
- Why (Rationale)
- Expected (Request + Result)
- Blocking: yes | no
- Confidence
- Evidence

Request, Rationale, and Result are carried by `Why` (Rationale) and `Expected` (Request + Result); do not add separate Request/Rationale/Result fields. `render-report.py` splits blocking and non-blocking findings into `report.md`.

## Routing

| Situation | Next step |
|---|---|
| Comments are ready | `review-report` |
| A conclusion lacks evidence | Return to `review-diff`; add evidence or delete |
| Major rewrite needed | Comment first, then move offline; write back the conclusion |

## Common smells

- LGTM-style empty comments.
- "Best practice" as the only reason.
- Marking a nitpick as blocking.
- Commands, rhetorical questions, sarcasm, or personal attacks.
- Pointing out a problem without the expected result.
- Comments unrelated to the PR scope.
- Multiple problems in one comment.
- Copy-pasting the same comment across files.
