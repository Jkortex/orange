---
title: "Review the diff"
date: 2026-12-21
name: "review-diff"
version: "1.0.0"
author: "Orange"
category: "code-review"
description: "Review a diff or commit range in risk order and record evidence-backed blocking and non-blocking findings. Use when context is clear and correctness, security, tests, or maintainability issues must be found."
tags:
  - "code-review"
  - "agent-skills"
---

# Review the diff

Goal: find issues that affect correctness, security, or maintainability, and make every conclusion verifiable.

Language: write state files and user-facing artifacts in English; chat replies may use the user's language. Keep code, commands, identifiers, and quoted errors unchanged.

## Boundaries

Responsible for:

- Reading the diff in risk order
- Recording findings, evidence, blocking status, and confidence
- Separating issues introduced by this PR from pre-existing issues
- Suggesting comment signals

Not responsible for:

- Final verdict (`review-report`)
- Polishing comments (`review-comments`)
- Changing code directly (unless explicitly asked, with approval before modification)
- Debugging/fixing bugs found in review; pause with a debug handoff instead (`G3H`)

## Preconditions

- `context.md` is complete: what / why / how to test are clear.
- `sensors.md` exists: tests, lint, typecheck, build, secret scan ran, or are explicitly `NOT RUN`.
- The reviewed range is recorded in `meta.txt`/`scope.md`; if `meta.txt` says `worktree=dirty`, note the risk in findings.
- If `meta.txt` says `status=paused_for_debug`, refuse to continue review; only accept explicit fix-complete input and then resume through G3R.
- If not, return to `review-context` or `code-review-harness` G2.

## Bug found: pause and hand off

When you find a blocking bug (confirmed, or suspected blocking bug needing reproduction/root cause):

1. Record it in `findings.md` with location, evidence, blocking flag, confidence, and classification (`confirmed` / `suspected`).
2. Collect the remaining possible issues already visible in the reviewed scope; do not start a fix or deep debugging here.
3. Write `.review/<id>/debug-handoff.md` using [../code-review-harness/assets/debug-handoff-template.md](/skills/code-review-harness/assets/debug-handoff-template) and update `meta.txt` with `status=paused_for_debug` and `handoff=debug-handoff.md`.
4. Stop reviewing immediately after the handoff. Do not continue remaining files, run new review sensors, write/refresh `report.md`, or change code in this session.

While paused, this session only waits for user input reporting the bug fix is complete (or explicit cancellation). Refuse any request to continue review tasks until that input arrives. On fix-complete input, resume with G3R: verify each handoff finding, run sensors, delta-review the fix, update finding statuses, then continue the unreviewed scope.

## Review order

1. Correctness and acceptance criteria
2. Security and permissions
3. Error handling and edge cases
4. Tests
5. Complexity and readability
6. Consistency and team conventions
7. Naming
8. Resource management
9. Scalability
10. Cross-platform compatibility
11. Documentation

Detailed questions: [review-focus.md](/skills/code-review-harness/references/review-focus).

## Finding format

Every finding goes into `.review/<id>/findings.md`:

```markdown
### F1 [needs change] `path/to/file.ts:42`

- Observation: (what the code actually does)
- Why: (why it is a problem: ticket/convention/test/repro/precedent)
- Expected: (what done looks like)
- Blocking: yes / no
- Confidence: high / medium / low
- Evidence: (command output, link, repro steps)
```

Without evidence, write a question instead:

```markdown
### Q1 [question] `path/to/file.ts:42`

- Question:
- What would change my mind:
```

## Evidence rules

Acceptable evidence:

- Ticket / acceptance criteria
- Team team review agreement / `AGENTS.md` / convention link
- Neighboring code or precedent PR
- Test, lint, typecheck, or build output
- Reproduction steps, logs, screenshots
- Official docs or language specification

Not evidence:

- "I feel"
- "Best practice"
- "I would write it this way"
- An unlinked "team convention"
- The model's own inference

## Scope rules

- Report only issues introduced or modified by the reviewed PR or commit range.
- The review target is the aggregate net diff of the range; use commit messages and per-commit stats to understand intent, and use `git show <sha>` when an intermediate commit must be inspected.
- Start from `brief.md`, `meta.txt`, and `diff.numstat`; inspect targeted files with `git diff <base_sha> <head_sha> -- <path>` or `git show <sha>`. Do not dump `diff.patch` or `commit-messages.txt` wholesale into context.
- Pre-existing or out-of-range issues: list as non-blocking and suggest a separate task; do not block this review.
- Unrelated refactors: suggest a separate PR; do not mix them into the review.
- Generated code, vendor, lock files: verify generator and version; do not review line by line.
- Large renames/moves: confirm behavior is unchanged; use tooling instead of reading every line.
- When the change was produced with an LLM, apply the extra checks in [review-focus.md](/skills/code-review-harness/references/review-focus): hallucinated APIs/dependencies, scope creep, swallowed errors, self-fulfilling tests, and artifacts left in intermediate commits.

## Volume and deduplication

- Keep 10–15 findings per review; beyond that, keep only high-value items.
- Merge similar issues: one representative location + impact scope.
- Write the same architectural point once, in the report summary, not on every file.
- Formatting, spacing, and debug leftovers belong to formatter/lint, not human comments.

## Self-check

Before output, ask for each finding:

- Was this issue introduced by this PR?
- Am I repeating what linter or tests already said?
- Is the basis a convention, ticket, test, or reproduction, or personal preference?
- If the author disagrees, can I show evidence?
- Is this blocking, or can it be a separate PR?
- Did I miss security, tests, or edge cases?
- Did I review only part of the diff because it is large? If so, state the uncovered scope.
- For LLM-assisted changes, did I check for hallucinated APIs/dependencies, scope creep, weakened tests, and history-only artifacts?

## Output

- `findings.md`: all findings + questions.
- Each has a signal, blocking flag, confidence, and evidence.
- If a blocking bug is found: `debug-handoff.md` + `meta.txt` `status=paused_for_debug`, then stop; do not produce a report or keep reviewing.
- State uncovered files/areas; do not pretend the whole diff was reviewed.

## Routing

| Situation | Next step |
|---|---|
| Findings are complete | `review-comments` |
| Blocking bug found | Write `debug-handoff.md`, set paused status, stop and wait for fix-complete input |
| Review paused (`status=paused_for_debug`) | Refuse further review work; wait for user fix-complete input or explicit cancel |
| User reports fix complete | G3R re-review fix delta, verify handoff findings, rerun sensors, resume unreviewed scope |
| Evidence is missing | Return to G2 or downgrade to a question |
| Context is insufficient | Return to `review-context` |
| Major rewrite / architecture discussion needed | Move offline; write back the conclusion (bookend) |
| High risk / low confidence | Mark `HUMAN_REVIEW` and hand to `review-report` |

## Common smells

- Reviewing style before correctness.
- Stopping at the first issue.
- Marking a nitpick as blocking.
- "Best practice" as the only reason.
- Reading only added lines, not callers and tests.
- Blaming this PR for pre-existing issues.
- Reviewing 5% of the diff and writing "no issues overall".
- Continuing to review, running review sensors, or rendering a report while paused for debug.
- Fixing code in the review session instead of handing off to a debug session.
