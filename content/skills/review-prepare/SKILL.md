---
title: "Prepare a PR"
date: 2026-12-21
name: "review-prepare"
version: "1.0.0"
author: "Orange"
category: "code-review"
description: "Author-side PR preparation: self-review, title, description, size, tests, and docs. Use before opening a PR, when writing a PR description, or when a PR needs to be made review-ready."
tags:
  - "code-review"
  - "agent-skills"
---

# Prepare a PR

Goal: a reviewer can enter the right mindset from the PR alone, without asking the author for background in chat.

Language: write state files and user-facing artifacts in English; chat replies may use the user's language. Keep code, commands, identifiers, and quoted errors unchanged.

## Boundaries

Responsible for:

- Self-reviewing the diff before submission
- Title, description, and test steps
- Size and split suggestions
- Tests, docs, labels, state
- Risk notes

Not responsible for:

- Reviewing someone else's PR (use `code-review-harness` review mode)
- Changing feature code directly (unless explicitly asked)
- Approving or merging on a human's behalf

## Hard rules

1. Be your own first reviewer: leave your desk for five minutes, come back, and pretend you do not know the code.
2. Title states the what; description states the why.
3. Target ≤500 changed lines, <20 files, reviewable in 30 minutes.
4. A behavior change without tests is not ready.
5. Do not approve your own PR.

## Protocol

1. **Self-review the diff**: read every file; remove debug leftovers, commented-out code, unrelated formatting, and accidental files.
2. **Write the title**: category prefix + concrete action, ≤80 characters. See [pr-readiness.md](/skills/code-review-harness/references/pr-readiness).
3. **Write the description**: context/why, what changed, how to test, linked ticket, before/after, docs. Copy ticket content in, do not only link it.
4. **Measure size**: run `review-scope.py` from the sibling `code-review-harness/scripts/` directory, resolved relative to this skill file rather than the current working directory: `python3 <code-review-harness>/scripts/review-scope.py --base <base> --head HEAD` (or `--last N` / `--commit REV`). If over the limit, propose a split: explicit AC, UI/business logic, feature flag, details/integration, refactor/feature.
5. **Add tests**: behavior changes have tests; failure paths and boundaries are covered; tests are repeatable.
6. **Update docs**: behavior, configuration, API, and migration docs.
7. **Set labels and state**: type, component, priority; `Draft` first, `Ready for Review` when ready.
8. **List risks**: security, data, public API, concurrency, no tests, oversized PR. If any apply, note that human review is required.
9. **Record state artifacts**: write `.review/<id>/scope.md`, `context.md`, and `sensors.md` using the harness templates and gates G0–G2 (resolved range, goal/acceptance criteria, what/why/how to test, checks run or `NOT RUN`). Use `run-sensors.py` for checks so full logs go to `.review/<id>/logs/` and `sensors.md` stays concise.
10. **Generate a PR draft**: fill [pr-template.md](/skills/code-review-harness/assets/pr-template), write `.review/<id>/pr-draft.md`, and show it to the user for confirmation. After explicit confirmation, write `.review/<id>/decisions.md`.

## Output

Write `scope.md`, `context.md`, `sensors.md`, and `pr-draft.md` in `.review/<id>/`; write `decisions.md` after human confirmation. `pr-draft.md` format:

```markdown
# PR Draft
- Title:
- Base / Head:
- Size: N files, +X/-Y (OK / EXCEEDED)
- Labels:
- State: Draft / Ready for Review

## Description
...

## How to test
1.
2.

## Risk
...

## Checklist
- [ ] self-review done
- [ ] tests added/updated
- [ ] docs updated
- [ ] ticket linked
- [ ] no debug leftovers
```

## Done criteria

- A reviewer can answer what / why / how to test from the PR alone.
- `.review/<id>/` contains `scope.md`, `context.md`, `sensors.md`, and `pr-draft.md`; `decisions.md` exists after confirmation.
- Size is within limits, or a split plan is provided.
- Tests, docs, labels, and ticket are complete.
- Risks are noted; points requiring human review are stated.

## Relation to the harness

- If the PR is already open and needs review, use `code-review-harness` review mode.
- If you are only reviewing local commits before pushing to dev/test, use `code-review-harness` `review` mode with `--base`, `--last`, or `--commit`; this prepare flow is for opening a PR.
- If the split is unclear, use the split strategies in `../code-review-harness/references/process.md`.
- If the team needs PR rules, use `review-process`.

## Common smells

- Title is only `fix bug` or an issue number.
- Description is one sentence: "changed per requirements".
- Linking the ticket instead of copying the context.
- 544 files and still calling it small.
- Debug code, comments, or `console.log` left in the diff.
- No tests but "works locally".
- Opening the PR before writing the description, then pulling reviewers in.
