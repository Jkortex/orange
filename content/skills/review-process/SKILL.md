---
title: "Team review process"
date: 2026-12-21
name: "review-process"
version: "1.0.0"
author: "Orange"
category: "code-review"
description: "Design and audit a team code review process: team review agreement, response times, blocking rules, approvals, automation, metrics, and retrospectives. Use when reviews are slow, inconsistent, or need automation."
tags:
  - "code-review"
  - "agent-skills"
---

# Team review process

Goal: make review executable, checkable, and improvable, not dependent on individual goodwill.

Language: write state files and user-facing artifacts in English; chat replies may use the user's language. Keep code, commands, identifiers, and quoted errors unchanged.

## Boundaries

Responsible for:

- Goals, workflow, team review agreement
- Response times, PR size, blocking criteria, approval policy
- Automation and gates
- Metrics and retrospectives
- Emergency path

Not responsible for:

- Reviewing a specific PR line by line (`review-diff`)
- Polishing individual comments (`review-comments`)
- Making decisions on the team's behalf

## Diagnose first

Pick one primary problem; do not change ten things at once:

| Symptom | Likely cause | Look at |
|---|---|---|
| Reviews are slow | Single senior, oversized PRs, unclear requirements, time zones | Workflow, response times, splitting |
| Reviews are inconsistent | No team review agreement, fuzzy blocking criteria, misconfigured tools | team review agreement, approval policy |
| Reviews are rubber stamps | LGTM culture, wrong metrics, no time | Incentives, automation, retrospective |
| Comments feel hostile | Tone, subjectivity, nitpicks, public shaming | Comment rules, team review agreement, training |
| Emergency bypass is routine | Emergency path too easy, poor planning | Emergency Playbook |
| Nobody wants to review | Work not counted, no recognition | Capacity planning, metrics, culture |

## Set goals

Pick one primary goal:

- Find bugs
- Maintainability
- Knowledge transfer
- Mentoring
- Recordkeeping

Add a second only after the first is stable. Do not pursue five at once.

## Four design questions

1. **Workflow**: start, request, mechanism, feedback loop, signoff, end.
2. **Review focus**: which of the 11 areas matter, and which never block.
3. **Blocking criteria**: what must change vs what can be a separate PR.
4. **Approval policy**: who approves, how many, can authors self-approve, who has the final call.

Write it into the team review agreement using [review-agreement-template.md](/skills/code-review-harness/assets/review-agreement-template).

## Key numbers

| Item | Recommendation |
|---|---|
| PR size | ≤500 changed lines, <20 files, reviewable in 30 minutes |
| Response time | Small team 12h; cross-timezone 24–36h; global 2 days; initial 10h/2 business days |
| Approvals | At least 2 |
| Self-approval | Disallowed by default; exceptions recorded |
| Nitpicks | Label, never block, omit by default |
| Review capacity | Reserve each sprint, like tech debt |
| Single review session | 45–60 minutes; split into 25–45 minute blocks |

## Automation

Before review:

- Formatting
- Lint
- Static analysis
- Automated tests

During review:

- PR templates by type
- PR validators (title, labels, size)
- `CODEOWNERS` / reviewer assignment
- Gate checks (lint, tests, secrets, coverage)
- Reminders and escalation

Principles:

- Start with lint + formatting only.
- If a machine can fix it, do not comment on it.
- Align tool configuration with team policy; create a task to verify after policy changes.
- Do not use a linter as a formatter.

## Metrics

Four signals:

- Code churn: rework after review
- Review time: PR open to merge
- Review participation: reviewers, comments
- PR size: files/lines

Rules:

- Metrics are signals, not goals.
- No individual league tables.
- Interpret alongside complexity, urgency, and unplanned work.
- If there is a metric, there is almost certainly a way to abuse it.

## Retrospective

Cadence:

- End of sprint: as needed
- End of major feature: possible
- Quarterly: recommended
- Year-end: mandatory
- End of project: possible
- After a production incident: recommended

Three steps: Discussion → Decision → Dissemination.

Ask only:

1. Where is the bottleneck?
2. Which rule is nobody following?
3. Which rule should be deleted?

Publishing changes: update team review agreement → reconfigure tools → update scripts/alerts → announce in the team meeting → remind gently while people adapt.

## Emergency path

- Valid: compliance deadline, security incident, active revenue loss.
- Invalid: boss deadline, deploy before PTO.
- Four bypasses: single approver, no approver, self-approval, manager/stakeholder approval.
- Each needs a reason, validity window, executor, and notification.
- Write an emergency procedure record afterward and run a retrospective.
- Make the emergency path intentionally tedious.

See [escalation.md](/skills/code-review-harness/references/escalation).

## Evaluating this skill

Do not wait for a better model; improve the process and skill.

1. **Build a golden set**: 10–20 historical PRs with known issues, false positives, and misses.
2. **Measure precision first**: run advisory for 2–4 weeks without blocking; record whether each finding holds.
3. **Then improve recall**: add high-value issue types after precision stabilizes.
4. **Abstract rules**: recurring issues go into `review-focus` or automated checks, not one-off memories.
5. **Lifecycle**: every rule needs an owner, validation, and retirement; rules that only accumulate rot.
6. **Feedback intake**: when real reviews produce `feedback.md`, sanitize false positives, misses, and workflow friction into the golden set; never upload feedback automatically.

## Output

Write `.review/<id>/process-review.md`:

```markdown
# Process Review
- Primary problem:
- Evidence:
- Current workflow:
- Gaps:
- Impact:
- Recommendations:
- Owner:
- Next step:
- Retrospective date:
```

## Routing

| Situation | Next step |
|---|---|
| Need a specific PR review | `code-review-harness` review mode |
| Need author-side PR preparation | `review-prepare` |
| Need emergency handling | `escalation.md` + organizational process |
| Need automation rollout | Start with lint/format, then gates |

## Common smells

- Change ten rules at once; nobody follows any.
- "Improve communication" with no owner or date.
- Using metrics as performance ratings.
- Emergency path so easy it becomes routine.
- team review agreement written once and filed away.
- Tool configuration disagrees with the stated policy.
- Retrospective turns into blame.
