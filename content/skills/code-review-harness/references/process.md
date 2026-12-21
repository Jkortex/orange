# Team Review Process

Goal: make review executable, checkable, and improvable, not dependent on individual goodwill.

## 1. Choose one goal

Pick one primary goal; add a second only after the first is stable.

| Goal | Fits | Cost |
|---|---|---|
| Find bugs | Many defects, frequent firefighting | Most comments do not target functional defects; do not make it the only goal |
| Maintainability | Most teams; a good first goal | Requires clear, executable standards |
| Knowledge transfer | High bus factor, many newcomers | Consumes senior time; document why, not how |
| Mentoring | Juniors/interns on the team | One senior with too many mentees lowers quality |
| Recordkeeping | Want a change timeline | Authors must write complete PRs; external systems may disappear |

## 2. Four questions the process must answer

### Workflow

1. Starting point: what triggers review
2. Request: how to open a PR, what to fill in, whom to assign
3. Mechanism: which tool, what reviewers look at
4. Feedback loop: how to comment, how authors respond, how many rounds
5. Signoff: how many approvals, which checks must pass
6. End point: merge, deploy, QA

### Review focus

Complexity, consistency, conventions, cross-platform, documentation, error handling, naming, resource management, scalability, security, tests.

The team must state which are priorities and which never block.

### Blocking criteria

| Should block | Should not block |
|---|---|
| Fails acceptance criteria | Personal style, spacing, indentation |
| Security vulnerability | Documentation typos |
| Major convention violation | Missing optional feature |
| Code smell / anti-pattern | Unrelated small refactor |
| Regression | Suggestions unrelated to this PR |
| Performance/resource issue | |
| Existing test failures | |

### Approval policy

- Who can approve: all developers? seniors? managers? QA?
- How many: at least 2 is recommended.
- Can authors self-approve: no by default.
- Informational reviewers: read-only; decide whether they get approval rights.
- Changes affecting the whole team: require all core members.

## 3. What the team review agreement must contain

1. Goals
2. Tools and workflow
3. Author responsibilities
4. Reviewer responsibilities
5. Review focus
6. Blocking / non-blocking lists
7. Approval policy
8. Response times
9. PR size
10. Nitpick rules
11. Consequences for violations

Response time reference:

| Team shape | Response time |
|---|---|
| Small, same office | 12 hours |
| 14 people across Pacific/Eastern | 24–36 hours |
| Globally distributed | 2 days |
| Initial compromise | 10 hours ideal, 2 business days acceptable |

PR size:

- ≤500 changed lines
- <20 files
- Target: detailed review in 30 minutes

Nitpicks:

- Label them
- Never block
- Consider a one-month "no nitpick" experiment

Self-approval:

- Disallowed by default
- Only exception: discussed and recorded by the team, supported by tooling, emergency-only, reason required, with an Emergency Playbook entry

Consequences:

- Write them next to the policy
- Enforce them
- Light: buy coffee; heavy: revoke permissions, training, manager escalation

## 4. Automation

Before review:

- Formatting
- Lint
- Static analysis
- Automated tests

During review:

- PR templates by type (feat/fix/docs/chore/breaking)
- PR validators (title format, labels, size)
- Reviewer assignment (`CODEOWNERS`)
- Gate checks (lint, tests, secrets, coverage)
- Reminders and escalation (24 hours without review, unaddressed comments)

Principles:

- Start with lint + formatting gates only.
- Do not use a linter as a formatter.
- If a machine can fix it, do not comment on it.
- Do not use metrics in isolation.

## 5. Metrics

| Metric | Meaning | Misuse risk |
|---|---|---|
| Code churn | Rework after review | High may mean over-strict review or poor code |
| Review time | PR open to merge | Fast may mean good collaboration or rubber-stamping |
| Review participation | Reviewers, comments | Low may mean uneven assignment or oversized PRs |
| PR size | Files/lines | Small may mean good planning or hidden work |

Rule: **if there is a metric, there is almost certainly a way to abuse it.** Treat metrics as signals, not goals.

## 6. Retrospective

Cadence: end of sprint (as needed), end of a major feature, quarterly, year-end (mandatory), end of project, after a production incident.

Three steps: Discussion → Decision → Dissemination.

Ask only three questions:

1. Where is the bottleneck?
2. Which rule is nobody following?
3. Which rule should be deleted?

Publishing changes: update team review agreement → reconfigure tools → update scripts/alerts → announce in the team meeting → remind gently while people adapt.

## 7. Reducing delays

- Single senior bottleneck: let all developers approve; not every PR needs a senior; treat unfamiliar reviews as learning.
- Unclear PR: templates for context; authors explain why; preparing a PR is professional work, not a burden.
- Too many files: split earlier; if too late, ask the author to act as a guide and run a mob review.
- Feature too large: split during planning. Five strategies: explicit AC, separate UI/business logic, feature flags, separate details/integration, separate refactor/feature.
- Endless discussion: switch to synchronous when stuck; write conclusions back.
- Repeated refactors: align during design; write AC; use review milestones.

Review milestones:

- After first implementation or bug fix
- During development (for people needing heavy guidance, even every commit)
- At task assignment
- At the midpoint of the deadline
- Before opening the PR

## 8. Process loopholes

| Loophole | Fix |
|---|---|
| Undefined process | Draw a baseline workflow and write it into the team review agreement |
| No time to review | Include review time in story estimates; make it a task; fixed review hours; reserve 20% sprint capacity |
| Tool misconfiguration | Align intent with configuration; create a task to verify tooling after process changes |
| No feedback culture | Retrospectives, public celebration, manager self-check |
| Approval-count metrics | Metrics as signals; team goals; no individual league tables |
| Emergency abuse | Make the emergency path intentionally tedious |
