---
title: "Produce the review report"
date: 2026-12-21
name: "review-report"
version: "1.0.0"
author: "Orange"
category: "code-review"
description: "Assemble a review verdict, evidence, findings, open questions, and human sign-off. Use when findings are ready and a review report or approve/request-changes decision is needed."
tags:
  - "code-review"
  - "agent-skills"
---

# Produce the review report

Goal: turn findings into a report a human can decide on quickly, and separate "recommendation" from "approval".

Language: write state files and user-facing artifacts in English; chat replies may use the user's language. Keep code, commands, identifiers, and quoted errors unchanged.

## Boundaries

Responsible for:

- Choosing a verdict
- Assembling the report
- Marking risk and checks not run
- Listing questions that need a human
- Recording the human's decision

Not responsible for:

- Discovering new issues (`review-diff`)
- Polishing every comment (`review-comments`)
- Approving or merging on a human's behalf

## Verdict

| Verdict | Condition |
|---|---|
| `APPROVE` | No blocking findings; evidence complete; checks ran or are explicitly waived |
| `COMMENT` | Only non-blocking findings; mergeable but improvable |
| `REQUEST_CHANGES` | At least one blocking finding |
| `NEEDS_CONTEXT` | Cannot determine what/why/how to test |
| `HUMAN_REVIEW` | High risk, low confidence, conflicting conventions, or unverifiable |

Rules:

- The verdict must match findings: no `APPROVE` when a blocking finding exists.
- `APPROVE` is a recommendation, not approval.
- If a critical check is `NOT RUN`, do not `APPROVE`; use at least `HUMAN_REVIEW`.
- For security, billing, data, public API, or concurrency risk, use at least `HUMAN_REVIEW`.

## Report structure

Use [report-template.md](/skills/code-review-harness/assets/report-template):

1. Title, PR (optional for local commits), Range, verdict, risk, scope, review mode
2. Evidence table: commands, results, evidence
3. Blocking findings
4. Non-blocking findings
5. Questions / missing context
6. Praise
7. Human decision required
8. Next action

Preferred assembly: write findings in `findings.md`, then run `render-report.py` from the sibling `code-review-harness/scripts/` directory (resolve it relative to this skill file, not the current working directory):

```bash
python3 <code-review-harness>/scripts/render-report.py .review/<id> \
  --verdict REQUEST_CHANGES --risk medium --title "feat: ..."
```

It fills Range/Scope from `meta.txt`, copies the Evidence table from `sensors.md`, splits blocking/non-blocking findings, and runs `validate-report.py`. Use `--praise`, `--human-decision`, and `--next-action` only when the defaults need custom wording; manual edits must still pass `validate-report.py`.

Requirements:

- Every blocking finding has `path:line`, Observation, Why, Expected, Confidence, and Evidence.
- `Range` and `Scope` are filled in; local commit ranges name the selector and resolved SHAs.
- Checks not run are marked `NOT RUN` with a reason.
- Never write "approved" when you only recommend it.
- Never write "no issues overall" without evidence.

## Human gate

Ask the human first:

- Post comments?
- Request changes?
- Approve?
- Merge?
- Push the reviewed branch to dev/test?
- Push a fix?
- Accept a risk or waiver?

After explicit approval, record `.review/<id>/decisions.md`:

```markdown
# Decisions
- Reviewer:
- Decision: APPROVE / REQUEST_CHANGES / COMMENT / HOLD
- Approved external actions:
- Conditions:
- Timestamp:
```

Default is read-only. Without a record, do not execute external actions.

Optional feedback: at G5, if the human rejects a finding as a false positive, reports a missed issue, or notes workflow friction, record it in `.review/<id>/feedback.md` using [feedback-template.md](/skills/code-review-harness/assets/feedback-template). Skip when there is nothing to report; feedback is local and never uploaded.

## Escalation

Set the verdict to at least `HUMAN_REVIEW` when:

- Security, authentication, payments, PII, permissions
- Billing, tax, invoicing, reconciliation
- Data migration, deletion, irreversible operations
- Breaking changes to public APIs/protocols
- Concurrency, distributed systems, infrastructure
- Behavior change without tests
- Review scope (PR or commit range) >500 changed lines or >20 files
- Low confidence or insufficient evidence
- Conflicting team conventions with no team review agreement answer

When escalating, include facts, evidence, at least two options, a recommendation, and the specific question the human must answer. See [escalation.md](/skills/code-review-harness/references/escalation).

## Stop conditions

- `meta.txt` has `status=paused_for_debug`: **do not produce, render, or update a report/verdict**. Refuse further review work and point to `debug-handoff.md`; wait for explicit fix-complete input, then G3R re-review before reporting.
- The report does not pass `validate-report.py`: do not deliver it.
- No human approval: do not execute external actions.
- A critical check is `NOT RUN` and cannot be run: do not write `APPROVE`.
- Scope coverage is unclear: do not write "reviewed everything".

## Routing

| Situation | Next step |
|---|---|
| Comments are not ready | Return to `review-comments` |
| Evidence is insufficient | Return to `review-diff` or G2 |
| Review paused for debug (`status=paused_for_debug`) | Refuse report generation; wait for user fix-complete input, then G3R re-review |
| Fix complete after pause | Run G3R, update findings, then compose report |
| Team process needs improvement | `review-process` |
| Human approved | Execute only the approved scope; do not expand it |

## Common smells

- Blocking findings but `APPROVE`.
- "Tests pass" without running tests.
- Treating `APPROVE` as automatic merge.
- A report with conclusions but no evidence.
- Missing `Range` or `Scope`, or a non-English report structure that fails `validate-report.py`.
- Omitting risk, checks not run, or uncovered scope.
- Human approved "post comments" but the agent also approves.
- Pushing the reviewed branch without explicit human approval.
- Rendering or updating a report while the review is paused for debug.
