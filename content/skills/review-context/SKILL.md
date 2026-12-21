---
title: "Understand the PR"
date: 2026-12-21
name: "review-context"
version: "1.0.0"
author: "Orange"
category: "code-review"
description: "Reconstruct review context before review: commit range or PR, what changed, why, how to test, risk, and review plan. Use when starting a review, when a PR or commit range is hard to understand, or when review scope is unclear."
tags:
  - "code-review"
  - "agent-skills"
---

# Understand the PR

Goal: know what the change solves, why it is implemented this way, and how to verify it before judging code.

Language: write state files and user-facing artifacts in English; chat replies may use the user's language. Keep code, commands, identifiers, and quoted errors unchanged.

## Boundaries

Responsible for:

- Reading commit range metadata, commit messages, PR description, ticket, and acceptance criteria
- Reading diff stat, commits, and surrounding code
- Classifying change type and risk
- Planning review order
- Listing missing context

Not responsible for:

- Finding specific defects (`review-diff`)
- Writing comments (`review-comments`)
- Final verdict (`review-report`)

## Protocol

1. **Read scope metadata**: start with `.review/<id>/brief.md`, `meta.txt`, and `diff.numstat`, plus PR metadata if the review is PR-based. Open `commits.txt` or `commit-stats.txt` only as needed; read `commit-messages.txt` or `diff.patch` only for specific commits/files, and prefer `git diff <base_sha> <head_sha> -- <path>` or `git show <sha>`.
2. **Read the goal and acceptance criteria**: ticket, PR description, design docs, or the goal/acceptance criteria the user provided for a local commit range. If the key content is not in the repo, copy it into `context.md` first.
3. **Read diff stat**: files, added/deleted lines, largest files, unrelated changes.
4. **Classify the change**: `feat` / `fix` / `docs` / `chore` / `breaking`; each has different review priorities.
5. **Read surrounding code**: only callers, callees, tests, and configuration needed to understand the change. Do not scan the whole repository.
6. **Write three sentences**:
   - What: what changed in this range
   - Why: why, with evidence
   - How to test: how someone else verifies it
7. **Assign risk**: security, data, public API, concurrency, no tests, oversized range.
8. **Plan review order**: high-risk files first; generated code and lock files later or skipped.
9. **List missing context**: if you cannot write what/why/test, list at most three must-answer questions.
10. **Write `context.md`** using the template in [gates.md](/skills/code-review-harness/references/gates) G1. Include the resolved commit range and commit count.

## Continue or stop

Continue to G3 when:

- All three sentences can be written
- `How to test` is executable
- Acceptance criteria exist (from a ticket, PR, or the user's goal for the commit range)

Stop when:

- The description is only "changed per requirements"
- Goal/acceptance criteria are missing and correctness is unknowable
- The diff includes large unrelated changes and scope is unclear
- The author cannot explain what changed

When stopping, output `NEEDS_CONTEXT` with concrete questions:

```text
1. Which acceptance criterion does this PR map to? Please paste the key items.
2. Why choose approach A over B? Is there a design document?
3. How do I reproduce or verify this locally? Please provide commands or steps.
```

## Output

Write `.review/<id>/context.md` with:

- Range / commit count
- What / Why / How to test
- Change type / risk
- Review plan
- Missing context

## Done criteria

- You can explain the PR in three sentences.
- You know which files to read first and why.
- Missing information is listed and not filled in by guessing.
- Risk level is recorded.

## Routing

| Situation | Next step |
|---|---|
| Context is complete | `review-diff` |
| Context is missing | Ask the author; do not review |
| PR is too large | Split or request a navigation note; consider a mob review |
| Team process support needed | `review-process` |

## Common smells

- Reading the diff without reading the description or goal.
- Treating an issue number or commit subject as full context.
- Reviewing commits without recording the goal or acceptance criteria.
- Ignoring a dirty worktree or a stale base branch.
- Grepping the whole repo immediately (context dumping).
- Discovering halfway through that the PR is not ready.
- Filling missing requirements with assumptions, then judging against them.
- Reading only added lines, not callers and tests.
